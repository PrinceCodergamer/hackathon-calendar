"""Human-friendly rendering of hackathons and deadlines for Telegram messages."""
from datetime import datetime

from .util.time import now_utc, to_local


def fmt_dt(dt: datetime | None, tzname: str) -> str:
    """Naive-UTC datetime -> 'Sat 05 Sep 09:00 PM' local style string."""
    if not dt:
        return "–"
    local = to_local(dt, tzname)
    return local.strftime("%a %d %b %I:%M %p")


def fmt_dt_date(dt: datetime | None, tzname: str) -> str:
    """Naive-UTC datetime -> 'Sat, 05 Sep 2026' local date-only string."""
    if not dt:
        return "–"
    local = to_local(dt, tzname)
    return local.strftime("%a, %d %b %Y")


def days_left(dt: datetime | None, tzname: str, *, now: datetime | None = None) -> int | None:
    """Whole days from today (local) until the local deadline. Negative = past."""
    if not dt:
        return None
    local_now = to_local(now or now_utc(), tzname).date()
    local_deadline = to_local(dt, tzname).date()
    return (local_deadline - local_now).days


def deadline_label(dt: datetime, tzname: str, lookaheads: tuple[int, ...]) -> str:
    """Short human label for a deadline: 'Today' / 'tomorrow' / 'N days left' / date."""
    d = days_left(dt, tzname)
    if d is None:
        return "–"
    if d < 0:
        return f"passed {abs(d)}d ago"
    if d == 0:
        return "🔥 TODAY"
    if d == 1:
        return "tomorrow"
    if d in lookaheads:
        return f"⏳ {d} days left"
    return fmt_dt_date(dt, tzname)


def milestone_line(label: str, dt: datetime | None, tzname: str, lookaheads: tuple[int, ...]) -> str:
    """A single '<label> <date-time> (<status>)' line used inside cards/reminders."""
    parts = [label, fmt_dt(dt, tzname)]
    if dt:
        parts.append(f"({deadline_label(dt, tzname, lookaheads)})")
    return " ".join(p for p in parts if p)


def escape_html(text: str) -> str:
    """Escape a string for Telegram HTML parse_mode."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def hackathon_card(h, tzname: str, lookaheads: tuple[int, ...]) -> str:
    """Message body for a single hackathon (used in /discover, /search, /today)."""
    lines = [
        f"<b>{escape_html(h.title)}</b>",
        f"🏷 {escape_html(h.source)}",
        milestone_line("📅 Register by", h.registration_deadline, tzname, lookaheads),
        milestone_line("🕐 Submit by", h.submission_deadline, tzname, lookaheads),
    ]
    if h.location:
        lines.append(f"📍 {escape_html(h.location)}")
    if h.prizes:
        lines.append(f"🏆 {escape_html(str(h.prizes))}")
    if h.mode:
        lines.append(f"🖥 {escape_html(h.mode)}")
    lines.append(f"🔗 <a href='{escape_html(h.url)}'>Open</a>")
    return "\n".join(lines)