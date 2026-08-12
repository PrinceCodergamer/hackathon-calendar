"""Pytest fixtures: isolate tests against a throwaway SQLite DB."""
import pytest

from hackathon_calendar.core import config, db


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    """Point settings + engine at a fresh temp DB for the duration of a test."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    config.get_settings.cache_clear()
    db._engine = None
    db._SessionLocal = None
    db.init_db()
    try:
        yield
    finally:
        db._engine = None
        db._SessionLocal = None
        config.get_settings.cache_clear()