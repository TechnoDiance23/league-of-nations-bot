from unittest.mock import AsyncMock

import pytest

from cogs import treaties_icj as tic
from utils.storage import delegates_storage, icj_storage, treaties_storage


def _treaty():
    return {"id": "TRT-2026/001", "signed": ["sponsor"], "signed_names": ["Sponsor"], "ratified": [], "ratified_names": []}


def test_treaty_sign_ratify_withdraw_state_machine():
    t = _treaty()
    assert tic.treaty_sign(t, "Nova Roma", "nova roma") is True
    assert tic.treaty_sign(t, "Nova Roma", "nova roma") is False  # idempotent
    changed, newly = tic.treaty_ratify(t, "Nova Roma", "nova roma")
    assert changed and not newly
    assert tic.treaty_ratify(t, "Nova Roma", "nova roma") == (False, False)
    assert tic.treaty_withdraw(t, "Nova Roma", "nova roma") is True
    assert "nova roma" not in t["signed"] and "nova roma" not in t["ratified"]
    assert t["withdrawn"] == ["nova roma"] and t["withdrawn_names"] == ["Nova Roma"]
    assert tic.treaty_withdraw(t, "Nova Roma", "nova roma") is False
    # Re-joining clears the withdrawal record.
    assert tic.treaty_sign(t, "Nova Roma", "nova roma") is True
    assert t["withdrawn"] == [] and t["withdrawn_names"] == []


def test_ratify_without_signature_signs_first():
    t = _treaty()
    changed, newly = tic.treaty_ratify(t, "Atlantis", "atlantis")
    assert changed and newly
    assert "atlantis" in t["signed"] and "atlantis" in t["ratified"]


def test_case_and_treaty_ids_never_overwrite():
    icj_storage.set("ICJ-2026/001", {"id": "ICJ-2026/001"})
    icj_storage.set("ICJ-2026/005", {"id": "ICJ-2026/005"})
    assert tic.next_icj_case_id(2026) == "ICJ-2026/006"
    treaties_storage.set("TRT-2026/003", {"id": "TRT-2026/003"})
    from utils.storage import next_sequential_id

    assert next_sequential_id(treaties_storage, "TRT", 2026) == "TRT-2026/004"


def _judge(fakes, guild, uid=500, admin=False):
    role = fakes.Role(77, tic.ROLE_JUDGE)
    return fakes.Member(uid, guild, roles=[role], administrator=admin)


def test_court_ruling_block_rules(fakes, guild, set_config):
    judge = _judge(fakes, guild)
    assert tic.court_ruling_block({"plaintiff_uid": "1"}, judge) is None
    assert tic.court_ruling_block({"plaintiff_uid": "500"}, judge) == "court.party_cannot_judge"
    assert tic.court_ruling_block({"verdict": "done"}, judge) == "court.already_decided"
    admin = _judge(fakes, guild, uid=501, admin=True)
    assert tic.court_ruling_block({"plaintiff_uid": "501"}, admin) is None
    set_config({"governance": {"court": {"allow_party_judge": True}}})
    assert tic.court_ruling_block({"plaintiff_uid": "500"}, judge) is None


def test_only_court_members_may_rule(fakes, guild):
    outsider = fakes.Member(600, guild)
    assert not tic._is_icj_or_admin(outsider)
    assert tic._is_icj_or_admin(_judge(fakes, guild, uid=601))
    delegates_storage.set("602", {"office_code": "UYD"})
    assert tic._is_icj_or_admin(fakes.Member(602, guild))


async def _submit_modal(modal, interaction, **values):
    for name, value in values.items():
        getattr(modal, name)._value = value
    await modal.on_submit(interaction)


async def test_icj_case_flow_file_rule_and_block_second_verdict(fakes, guild, monkeypatch):
    court = fakes.TextChannel(10, "yargi-divani-icj-court", guild)
    archive = fakes.TextChannel(11, "yargi-arsivi-icj-archive", guild)
    monkeypatch.setattr(tic, "publish_to_gazette", AsyncMock(return_value=None))

    plaintiff = fakes.Member(700, guild)
    ix = fakes.interaction(plaintiff, guild, court)
    await _submit_modal(
        tic.ICJModal("Nova Roma"),
        ix,
        defendant_input="Atlantis",
        subject="Treaty breach",
        details="Article 3 was breached.",
    )
    cases = icj_storage.read()
    assert list(cases) == [next(iter(cases))]
    case_id, case = next(iter(cases.items()))
    assert case_id.startswith("ICJ-") and case["plaintiff_uid"] == "700"
    assert court.sent, "case card must be posted to the court channel"

    # The plaintiff, even as a judge, may not rule on their own case.
    view = tic.ICJActionView(case_id)
    plaintiff.roles.append(fakes.Role(77, tic.ROLE_JUDGE))
    ix_self = fakes.interaction(plaintiff, guild, court)
    assert await view._require_judge(ix_self) is False

    judge = _judge(fakes, guild, uid=701)
    ix_judge = fakes.interaction(judge, guild, court)
    assert await view._require_judge(ix_judge) is True
    await _submit_modal(tic.ICJVerdictModal(case_id, "Dava Reddedildi · Case Dismissed"), ix_judge, verdict="Dismissed.", emsal_ilkesi="")
    decided = icj_storage.get(case_id)
    assert decided["judge_id"] == "701" and decided["verdict"] == "Dismissed."
    assert archive.sent, "verdict must be archived"

    # A second verdict is refused.
    other = _judge(fakes, guild, uid=702)
    ix2 = fakes.interaction(other, guild, court)
    await _submit_modal(tic.ICJVerdictModal(case_id, "Davacı Haklı · Claim Upheld"), ix2, verdict="Upheld.", emsal_ilkesi="")
    assert icj_storage.get(case_id)["verdict"] == "Dismissed."
    ix2.response.send_message.assert_awaited()


def test_treaty_signing_authority(fakes, guild):
    from utils.constants import ROLE_FM, can_member_sign_for_state

    fm = fakes.Member(800, guild, roles=[fakes.Role(5, ROLE_FM)])
    citizen = fakes.Member(801, guild)
    assert can_member_sign_for_state(fm, {})
    assert not can_member_sign_for_state(citizen, {"office_code": "Vatandaş"})
    assert can_member_sign_for_state(citizen, {"office_code": "Pres."})


@pytest.mark.parametrize("text,expected", [("see EMS-2026/001 and ems-2026/002", ["EMS-2026/001", "EMS-2026/002"]), ("", [])])
def test_precedent_reference_extraction(text, expected):
    assert tic._extract_precedent_refs(text) == expected
