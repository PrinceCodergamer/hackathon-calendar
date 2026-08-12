"""Tests for free-text date / money parsing used by adapters."""
from hackathon_calendar.core.parsing import parse_date_range, parse_money, strip_html


def test_same_year_range():
    start, end = parse_date_range("Dec 11 - 15, 2026")
    assert start is not None and end is not None
    assert start.year == 2026 and start.day == 11
    assert end.year == 2026 and end.month == 12 and end.day == 15
    assert end > start


def test_day_only_end_infer_month():
    start, end = parse_date_range("Sep 23-30, 2026")
    assert start.month == 9 and start.day == 23
    assert end.month == 9 and end.day == 30


def test_cross_year_range():
    start, end = parse_date_range("Nov 21, 2026 - Jan 10, 2027")
    assert start.month == 11 and start.year == 2026
    assert end.month == 1 and end.year == 2027


def test_single_date():
    dt, dt2 = parse_date_range("Aug 5, 2026")
    assert dt is not None and dt2 is not None and dt == dt2


def test_garbage_returns_none():
    assert parse_date_range(None) == (None, None)
    assert parse_date_range("TBD") == (None, None)


def test_money_html_sanitized():
    assert parse_money("$<span data-currency-value>17,575</span>") == "$17,575"