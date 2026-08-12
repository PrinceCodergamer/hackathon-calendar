"""Tests for DB access + upsert idempotency (uses tmp_db fixture)."""
from sqlalchemy.exc import IntegrityError

from hackathon_calendar.core.db import session_scope
from hackathon_calendar.core.models import Hackathon, Subscription
from hackathon_calendar.core.upsert import upsert_hackathon


def test_upsert_idempotent(tmp_db):
    with session_scope() as s:
        upsert_hackathon(s, "devpost", "abc", title="One", url="https://u")
        upsert_hackathon(s, "devpost", "abc", title="One updated", url="https://u")
    with session_scope() as s:
        rows = s.query(Hackathon).all()
        assert len(rows) == 1  # second upsert updated in place, no duplicate
        assert rows[0].title == "One updated"


def test_unique_source_source_id(tmp_db):
    from sqlalchemy import text

    with session_scope() as s:
        upsert_hackathon(s, "devpost", "same", title="A", url="https://a")
    with session_scope() as s:
        upsert_hackathon(s, "devfolio", "same", title="B", url="https://b")  # different source: fine
    with session_scope() as s:
        assert s.query(Hackathon).count() == 2


def test_subscription_unique_per_chat(tmp_db):
    import pytest

    with session_scope() as s:
        h = upsert_hackathon(s, "devpost", "xyz", title="X", url="https://x")
        s.add(Subscription(chat_id=11, hackathon_id=h.id, is_registered=False))
    # A second subscription for the same chat+hackathon violates the unique constraint.
    with pytest.raises(IntegrityError):
        with session_scope() as s:
            s.add(Subscription(chat_id=11, hackathon_id=h.id, is_registered=True))
    with session_scope() as s:
        assert s.query(Subscription).count() == 1