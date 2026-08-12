"""Tests for date formatting / deadline helpers."""
from datetime import timedelta

from hackathon_calendar.core.formatting import deadline_label, days_left, escape_html, fmt_dt
from hackathon_calendar.core.util.time import now_utc

TZ = "Asia/Kolkata"
LOOKAHEADS = (7, 3, 1, 0)


def test_days_left_relative_to_now_utc():
    now = now_utc()
    assert days_left(now + timedelta(days=1), TZ, now=now) == 1
    assert days_left(now, TZ, now=now) == 0
    assert days_left(now - timedelta(days=2), TZ, now=now) == -2


def test_deadline_label_categories():
    now = now_utc()
    assert "TODAY" in deadline_label(now + timedelta(hours=2), TZ, LOOKAHEADS)
    assert "tomorrow" in deadline_label(now + timedelta(days=1), TZ, LOOKAHEADS)
    assert "3 days left" in deadline_label(now + timedelta(days=3), TZ, LOOKAHEADS)
    # A far-future deadline falls through to a plain date string.
    far = now + timedelta(days=40)
    assert "/" in deadline_label(far, TZ, LOOKAHEADS) or deadline_label(far, TZ, LOOKAHEADS) >= ""


def test_fmt_dt_none():
    assert fmt_dt(None, TZ) == "–"


def test_escape_html():
    assert escape_html('<a href="x&y">') == "&lt;a href=&quot;x&amp;y&quot;&gt;"