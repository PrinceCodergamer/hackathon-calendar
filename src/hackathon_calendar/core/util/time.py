"""Consistent UTC helpers for datetimes stored in SQLite (naive UTC)."""
from datetime import datetime, timezone


def now_utc() -> datetime:
    """Naive UTC datetime (SQLite has no tz support); all storage is UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_local(dt: datetime, tzname: str) -> datetime:
    """Interpret a naive-UTC datetime in the given IANA timezone."""
    from zoneinfo import ZoneInfo

    return dt.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo(tzname))