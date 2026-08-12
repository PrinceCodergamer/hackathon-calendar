"""Tests for the deadline-reminder selection + dedupe logic."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from hackathon_calendar.core import formatting as fmt
from hackathon_calendar.core.db import session_scope
from hackathon_calendar.core.models import ReminderLog, Subscription
from hackathon_calendar.core.upsert import upsert_hackathon
from hackathon_calendar.core.util.time import now_utc
from hackathon_calendar.scraper.jobs import due_reminders, reminder_text

TZ = "Asia/Kolkata"


def _local_today():
    return fmt.to_local(now_utc(), TZ).date()


def _deadline_in(days: int):
    """A naive-UTC datetime whose local calendar date is `days` days from today."""
    target = _local_today() + timedelta(days=days)
    now_local = fmt.to_local(now_utc(), TZ)
    local = now_local.replace(year=target.year, month=target.month, day=target.day)
    return local.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


def _add_registered(s, source_id, *, chat_id=111, reg_days=None, sub_days=None, registered=True):
    h = upsert_hackathon(
        s, "devpost", source_id, title=f"T {source_id}", url="https://example.com"
    )
    if reg_days is not None:
        h.registration_deadline = _deadline_in(reg_days)
    if sub_days is not None:
        h.submission_deadline = _deadline_in(sub_days)
    s.add(Subscription(chat_id=chat_id, hackathon_id=h.id, is_registered=registered))
    return h


def test_no_deadline_no_reminder(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", reg_days=None, sub_days=None)
        assert due_reminders(s, _local_today()) == []


def test_lookahead_day_selected_exactly(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", sub_days=3)
        due = due_reminders(s, _local_today())
    assert len(due) == 1
    assert due[0]["kind"] == "submission" and due[0]["days"] == 3


def test_other_days_not_selected(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", sub_days=4)  # not in {7,3,1,0}
        assert due_reminders(s, _local_today()) == []


def test_registration_and_submission_both_due(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", reg_days=1, sub_days=7)
        kinds = sorted(d["kind"] for d in due_reminders(s, _local_today()))
    assert kinds == ["registration", "submission"]


def test_unregistered_skipped(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", sub_days=3, registered=False)
        assert due_reminders(s, _local_today()) == []


def test_already_announced_is_deduped(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", sub_days=3)
    with session_scope() as s:
        first = due_reminders(s, _local_today())
        assert len(first) == 1
        # simulate having logged the reminder
        item = first[0]
        s.add(
            ReminderLog(
                subscription_id=item["sub"].id,
                chat_id=item["sub"].chat_id,
                kind=item["kind"],
                lookahead_days=item["days"],
                target_date=item["target"],
            )
        )
    with session_scope() as s:
        assert due_reminders(s, _local_today()) == []


def test_reminder_text_mentions_title_and_deadline(tmp_db):
    with session_scope() as s:
        _add_registered(s, source_id="x", sub_days=1)
        item = due_reminders(s, _local_today())[0]
        text = reminder_text(item, TZ)
    assert "T x" in text
    assert "Submission" in text
    assert "day" in text
    assert "example.com" in text