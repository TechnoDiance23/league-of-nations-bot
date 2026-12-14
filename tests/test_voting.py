import asyncio
from types import SimpleNamespace

import pytest

from cogs import voting
from utils.embed_factory import compute_vote_outcome
from utils.storage import delegates_storage, resolutions_storage, votes_storage
from utils.un_gazette import get_country_record, save_country_record


def _votes(yes=0, no=0, abstain=0, threshold="majority"):
    votes = {}
    for i in range(yes):
        votes[f"y{i}"] = {"choice": "yes"}
    for i in range(no):
        votes[f"n{i}"] = {"choice": "no"}
    for i in range(abstain):
        votes[f"a{i}"] = {"choice": "abstain"}
    return {"votes": votes, "threshold": threshold}


@pytest.mark.parametrize(
    ("yes", "no", "abstain", "threshold", "passed"),
    [
        (3, 2, 0, "majority", True),
        (2, 2, 5, "majority", False),  # tie rejects even with abstentions
        (1, 0, 10, "majority", True),  # abstentions are excluded
        (0, 0, 3, "majority", False),  # no yes votes
        (2, 1, 0, "two_thirds", True),  # exactly 2/3
        (3, 2, 0, "two_thirds", False),
        (4, 2, 9, "two_thirds", True),
        (5, 0, 1, "unanimity", True),
        (5, 1, 0, "unanimity", False),
    ],
)
def test_majority_rules(yes, no, abstain, threshold, passed):
    assert compute_vote_outcome(_votes(yes, no, abstain, threshold)) is passed


def test_override_precedence():
    assert voting.may_override_state_vote("Del.B.", "Asil")
    assert voting.may_override_state_vote("Asil", "Yedek")
    assert not voting.may_override_state_vote("Yedek", "Asil")
    assert not voting.may_override_state_vote("Asil", "Asil")
    assert not voting.may_override_state_vote("Asil", "Del.B.")
    assert not voting.may_override_state_vote("FM", "Yedek")


def _delegate(uid, code, nation="Nova Roma"):
    rec = {"user_id": str(uid), "nation": nation, "office_code": code, "status": "APPROVED"}
    delegates_storage.set(str(uid), rec)
    return rec


def _member(uid):
    return SimpleNamespace(id=uid, roles=[], guild=None)


def _eligible(uid, code, vote_data):
    rec = _delegate(uid, code)
    return voting.check_state_voter_eligibility(str(uid), _member(uid), rec, vote_data)


def test_primary_overrides_alternate_state_vote():
    vote = {"votes": {}}
    ok, res, _ = _eligible(11, "Yedek", vote)
    assert ok and res[2] == "Yedek"
    vote["votes"][res[0]] = {"choice": "no", "user_id": "11", "office_code": "Yedek"}
    ok, res, _ = _eligible(12, "Asil", vote)
    assert ok and res == ("state_" + res[0].split("_", 1)[1], "Nova Roma", "Asil")


def test_alternate_cannot_override_primary():
    vote = {"votes": {}}
    ok, res, _ = _eligible(21, "Asil", vote)
    vote["votes"][res[0]] = {"choice": "yes", "user_id": "21", "office_code": "Asil"}
    ok, _, err = _eligible(22, "Yedek", vote)
    assert not ok and "21" in err


def test_voter_can_change_own_vote():
    vote = {"votes": {}}
    ok, res, _ = _eligible(31, "Yedek", vote)
    vote["votes"][res[0]] = {"choice": "yes", "user_id": "31", "office_code": "Yedek"}
    ok, _, _ = _eligible(31, "Yedek", vote)
    assert ok


def test_designated_head_of_delegation_casts_state_vote():
    _delegate(40, "Del.B.")
    ok, _, err = _eligible(41, "Asil", {"votes": {}})
    assert not ok and "40" in err
    ok, res, _ = voting.check_state_voter_eligibility("40", _member(40), delegates_storage.get("40"), {"votes": {}})
    assert ok and res[2] == "Del.B."


@pytest.mark.parametrize("status", ["OBSERVER", "SUSPENDED"])
def test_observer_and_suspended_states_cannot_vote(status):
    rec = get_country_record("Nova Roma")
    rec["status"] = status
    save_country_record(rec)
    ok, _, _ = _eligible(50, "Asil", {"votes": {}})
    assert not ok


def test_citizen_cannot_vote():
    ok, _, _ = _eligible(60, "Vatandaş", {"votes": {}})
    assert not ok


def _passing_vote(vote_id="v1"):
    data = {
        "id": vote_id,
        "title": "Peace",
        "description": "Text",
        "mode": "state",
        "organ": "GA",
        "threshold": "majority",
        "author_id": "1",
        "author_name": "A",
        "author_nation": "Nova Roma",
        "votes": {"state_a": {"choice": "yes", "nation": "Nova Roma"}},
        "is_closed": False,
        "channel_id": None,
        "guild_id": None,
    }
    votes_storage.set(vote_id, data)
    return data


class _SlowBot:
    """get_channel yields control so concurrent finalisations interleave."""

    def get_channel(self, _cid):
        return None

    def get_guild(self, _gid):
        return None


async def test_concurrent_finalize_creates_one_resolution(monkeypatch):
    _passing_vote()
    real_set = votes_storage.set

    async def yielding_publish(*args, **kwargs):
        await asyncio.sleep(0)
        return None

    monkeypatch.setattr(voting, "publish_to_gazette", yielding_publish)
    monkeypatch.setattr(votes_storage, "set", real_set)
    await asyncio.gather(*(voting.finalize_vote(_SlowBot(), "v1") for _ in range(5)))
    assert votes_storage.get("v1")["is_closed"] is True
    assert len(resolutions_storage.read()) == 1


async def test_resolution_ids_do_not_collide_after_deletion(monkeypatch):
    async def noop(*a, **k):
        return None

    monkeypatch.setattr(voting, "publish_to_gazette", noop)
    for vid in ("v1", "v2", "v3"):
        _passing_vote(vid)
        await voting.finalize_vote(_SlowBot(), vid)
    ids = sorted(resolutions_storage.read())
    assert len(ids) == 3
    resolutions_storage.delete(ids[0])
    _passing_vote("v4")
    await voting.finalize_vote(_SlowBot(), "v4")
    assert len(resolutions_storage.read()) == 3  # nothing overwritten


def test_election_winner_rules():
    cands = [{"user_id": "1", "name": "A"}, {"user_id": "2", "name": "B"}]
    tie = {"candidates": cands, "votes": {"s1": {"choice": "1"}, "s2": {"choice": "2"}}}
    assert voting._compute_election_winner(tie) is None
    win = {"candidates": cands, "votes": {"s1": {"choice": "1"}, "s2": {"choice": "1"}, "s3": {"choice": "2"}}}
    assert voting._compute_election_winner(win)["user_id"] == "1"
    single = {"candidates": cands[:1], "votes": {"s1": {"choice": "1"}, "s2": {"choice": "reject"}}}
    assert voting._compute_election_winner(single) is None


async def test_concurrent_election_close_assigns_role_once(monkeypatch):
    """Regression: the election path awaited Discord calls before persisting is_closed."""
    votes_storage.set(
        "EL-1",
        {
            "id": "EL-1",
            "kind": "election",
            "office_key": "GA_PRES",
            "candidates": [{"user_id": "7", "name": "Seven", "nation": "Nova Roma"}],
            "votes": {"state_a": {"choice": "7"}, "state_b": {"choice": "7"}},
            "is_closed": False,
            "channel_id": None,
            "guild_id": 1000,
        },
    )
    calls = []

    async def fake_resolve(guild, uid):
        await asyncio.sleep(0)
        return SimpleNamespace(id=uid)

    async def fake_assign(guild, member, **kwargs):
        calls.append(member.id)
        await asyncio.sleep(0)

    async def noop(*a, **k):
        return None

    monkeypatch.setattr(voting, "resolve_member", fake_resolve)
    monkeypatch.setattr(voting, "assign_institutional_chair", fake_assign)
    monkeypatch.setattr(voting, "publish_to_gazette", noop)
    bot = SimpleNamespace(get_channel=lambda _c: None, get_guild=lambda _g: SimpleNamespace(id=1000))
    await asyncio.gather(*(voting.finalize_vote(bot, "EL-1") for _ in range(4)))
    assert calls == [7]
    assert votes_storage.get("EL-1")["winner_id"] == "7"
