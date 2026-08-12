"""Tests for announcement diffing (deadline changes, problem statements)."""
from datetime import timedelta

from hackathon_calendar.core.models import Hackathon
from hackathon_calendar.core.util.time import now_utc
from hackathon_calendar.scraper.jobs import announcement_text, changed_announcements
from hackathon_calendar.sources.base import ScrapedHackathon


def _existing(**kwargs) -> Hackathon:
    defaults = dict(source="devpost", source_id="h1", title="T", url="https://e.com")
    defaults.update(kwargs)
    return Hackathon(**defaults)


def _scraped(**kwargs) -> ScrapedHackathon:
    defaults = dict(source_id="h1", title="T", url="https://e.com")
    defaults.update(kwargs)
    return ScrapedHackathon(**defaults)


def test_unchanged_returns_empty():
    dt = now_utc() + timedelta(days=5)
    assert changed_announcements(_existing(submission_deadline=dt), _scraped(submission_deadline=dt)) == []


def test_submission_deadline_change_detected():
    old = now_utc() + timedelta(days=5)
    new = old + timedelta(days=2)
    anns = changed_announcements(_existing(submission_deadline=old), _scraped(submission_deadline=new))
    assert len(anns) == 1
    assert anns[0].kind == "deadline_change"
    assert "submission" in anns[0].body
    assert str(old.date()) in anns[0].body


def test_registration_deadline_change_detected():
    old = now_utc() + timedelta(days=3)
    new = old + timedelta(days=1)
    anns = changed_announcements(_existing(registration_deadline=old), _scraped(registration_deadline=new))
    assert len(anns) == 1
    assert "registration" in anns[0].body


def test_problem_statement_newly_published():
    anns = changed_announcements(
        _existing(problem_statement_url=None),
        _scraped(problem_statement_url="https://ps.example.com/doc"),
    )
    assert len(anns) == 1
    assert anns[0].kind == "problem_statement"
    assert anns[0].url == "https://ps.example.com/doc"


def test_problem_statement_unchanged_not_flagged():
    assert changed_announcements(
        _existing(problem_statement_url="https://ps.example.com/doc"),
        _scraped(problem_statement_url="https://ps.example.com/doc"),
    ) == []


def test_announcement_text_mentions_title():
    anns = changed_announcements(
        _existing(problem_statement_url=None),
        _scraped(problem_statement_url="https://ps.example.com"),
    )
    text = announcement_text(_existing(), anns[0])
    assert "T" in text
    assert "ps.example.com" in text