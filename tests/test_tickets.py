from types import SimpleNamespace
from unittest.mock import AsyncMock

from cogs import tickets
from utils.storage import tickets_storage


def _ticket(tid="MC-TCK-0001", channel_id=50, owner_id=10, status="open", **extra):
    rec = {
        "guild_id": 1000,
        "channel_id": channel_id,
        "owner_id": owner_id,
        "owner_name": "Owner",
        "subject": "Visa",
        "category_label": "Secretariat",
        "assigned_to_id": 20,
        "assigned_to_name": "Officer",
        "status": status,
        **extra,
    }
    tickets_storage.set(tid, rec)
    return rec


def test_tracking_ids_are_sequential_and_normalised():
    _ticket("MC-TCK-0007")
    assert tickets._next_tracking_id() == (8, "MC-TCK-0008")
    assert tickets._next_tracking_id() == (9, "MC-TCK-0009")
    assert tickets._normalize_tracking_id("#12") == "MC-TCK-0012"
    assert tickets._normalize_tracking_id("mc-tck-3") == "MC-TCK-0003"


def test_finished_tickets_are_not_matched_by_channel():
    _ticket("MC-TCK-0001", channel_id=50, status="closed")
    assert tickets._get_ticket_by_channel(50) == (None, None)
    _ticket("MC-TCK-0002", channel_id=50, status="open")
    assert tickets._get_ticket_by_channel(50)[0] == "MC-TCK-0002"


def test_owner_may_close_but_not_resolve(fakes, guild):
    tdata = _ticket()
    owner = fakes.Member(10, guild)
    officer = fakes.Member(20, guild)
    stranger = fakes.Member(30, guild)
    admin = fakes.Member(40, guild, administrator=True)
    assert tickets.can_close_ticket(owner, tdata, "closed")
    assert not tickets.can_close_ticket(owner, tdata, "resolved")
    assert tickets.can_close_ticket(officer, tdata, "resolved")
    assert tickets.can_close_ticket(admin, tdata, "resolved")
    assert not tickets.can_close_ticket(stranger, tdata, "closed")


def test_transcript_contains_header_messages_and_truncation_note():
    tdata = _ticket()
    data = tickets.build_ticket_transcript(
        "MC-TCK-0001",
        tdata,
        closer_name="Officer",
        closer_id=20,
        outcome="Resolved",
        resolution_note="Granted",
        closed_at="01.01.2026 10:00 UTC",
        message_lines=["[01.01 09:00] Owner: hello ğüş"],
        truncated=True,
    ).decode("utf-8")
    assert "MC-TCK-0001" in data and "Visa" in data and "Granted" in data
    assert "hello ğüş" in data
    assert f"first {tickets.TRANSCRIPT_MESSAGE_LIMIT} messages" in data


class _Channel(SimpleNamespace):
    async def history(self, limit=None, oldest_first=True):
        for i in range(3):
            yield SimpleNamespace(
                created_at=__import__("datetime").datetime(2026, 1, 1, 9, i),
                content=f"msg {i}",
                attachments=[],
                author=SimpleNamespace(display_name="Owner"),
            )

    async def send(self, *a, **k):
        return None

    async def delete(self, **k):
        self.deleted = True


async def test_close_lifecycle_dm_log_and_double_close_guard(fakes, guild, monkeypatch):
    _ticket()
    log_channel = fakes.TextChannel(60, "ticket-log", guild)
    channel = _Channel(id=50, category=None, deleted=False)
    owner_dm = SimpleNamespace(send=AsyncMock())
    owner = fakes.Member(10, guild)
    owner.send = owner_dm.send
    officer = fakes.Member(20, guild, manage_channels=True)
    monkeypatch.setattr(tickets.asyncio, "sleep", AsyncMock())

    ix = fakes.interaction(officer, guild, channel)
    await tickets._finalize_ticket_close(ix, outcome="Resolved", resolution_note="Done", status_value="resolved")

    rec = tickets_storage.get("MC-TCK-0001")
    assert rec["status"] == "resolved" and rec["dm_close_sent"] is True
    owner_dm.send.assert_awaited_once()
    assert log_channel.sent and log_channel.sent[0]["file"].filename == "MC-TCK-0001_transcript.txt"
    assert channel.deleted
    # Nothing about the transcript is persisted to storage.
    assert "transcript" not in str(rec).lower()

    # The record is finished: a second close finds no active ticket.
    ix2 = fakes.interaction(officer, guild, channel)
    await tickets._finalize_ticket_close(ix2, outcome="Again", resolution_note="x", status_value="resolved")
    assert owner_dm.send.await_count == 1


async def test_close_in_progress_blocks_second_close(fakes, guild):
    import time

    _ticket(status="closing", closing_started=time.time())
    officer = fakes.Member(20, guild, manage_channels=True)
    ix = fakes.interaction(officer, guild, _Channel(id=50, category=None))
    await tickets._finalize_ticket_close(ix, status_value="resolved")
    sent = ix.response.send_message.await_args.args[0]
    assert "already" in sent


async def test_owner_cannot_resolve_own_ticket(fakes, guild):
    _ticket()
    owner = fakes.Member(10, guild)
    ix = fakes.interaction(owner, guild, _Channel(id=50, category=None))
    await tickets._finalize_ticket_close(ix, outcome="Approved", status_value="resolved")
    assert tickets_storage.get("MC-TCK-0001")["status"] == "open"
