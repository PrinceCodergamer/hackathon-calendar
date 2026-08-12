"""Scheduled jobs: discovery scan + daily deadline reminders.

All date math happens in local time (settings.timezone); the DB stores naive UTC.
"""
import logging
from datetime import date

from sqlalchemy.orm import joinedload

from ..core import formatting as fmt
from ..core.config import get_settings
from ..core.db import init_db, session_scope
from ..core.models import Announcement, ChatPref, Hackathon, ReminderLog, ScrapeRun, Subscription
from ..core.notifications import send_message
from ..core.upsert import upsert_hackathon
from ..core.util.time import now_utc
from ..sources.base import ScrapedHackathon
from ..sources.registry import enabled_adapters

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Discovery scan + announcement diffing
# --------------------------------------------------------------------------
def changed_announcements(existing: Hackathon, h: ScrapedHackathon) -> list[Announcement]:
    """Detect meaningful changes between a stored hackathon and a fresh scrape.

    Pure function (unit-tested): returns Announcement objects for deadline changes
    and newly-appearing problem statements.
    """
    out: list[Announcement] = []
    for kind, old, new in (
        ("registration", existing.registration_deadline, h.registration_deadline),
        ("submission", existing.submission_deadline, h.submission_deadline),
    ):
        if old and new and old != new:
            out.append(
                Announcement(
                    kind="deadline_change",
                    title=f"{kind} deadline changed",
                    body=f"{kind} deadline: {old:%Y-%m-%d} → {new:%Y-%m-%d}",
                )
            )
    if existing.problem_statement_url != h.problem_statement_url and h.problem_statement_url:
        out.append(
            Announcement(
                kind="problem_statement",
                title="Problem statement published",
                body=str(h.problem_statement_url),
                url=h.problem_statement_url,
            )
        )
    return out


def announcement_text(h: Hackathon, ann: Announcement) -> str:
    header = "🆕" if ann.kind == "problem_statement" else "📌"
    lines = [
        f"{header} <b>{fmt.escape_html(h.title)}</b>",
        f"{ann.title}: {fmt.escape_html(ann.body)}",
    ]
    if ann.url:
        lines.append(f"🔗 <a href='{fmt.escape_html(ann.url)}'>Open</a>")
    return "\n".join(lines)


def _upsert_one(s, adapter_name: str, h: ScrapedHackathon) -> tuple[Hackathon, list[Announcement]]:
    existing = (
        s.query(Hackathon).filter_by(source=adapter_name, source_id=h.source_id).first()
    )
    new_anns = changed_announcements(existing, h) if existing is not None else []
    row = upsert_hackathon(
        s,
        adapter_name,
        h.source_id,
        title=h.title,
        url=h.url,
        start_date=h.start_date,
        end_date=h.end_date,
        registration_deadline=h.registration_deadline,
        submission_deadline=h.submission_deadline,
        prizes=h.prizes,
        location=h.location,
        mode=h.mode,
        problem_statement_url=h.problem_statement_url,
    )
    return row, new_anns


async def scrape_all() -> dict[str, int]:
    """Run every enabled adapter, upsert records, and notify subscribers of changes.

    Returns per-source counts. Announcement diffing (M5) runs inline: deadline
    changes and new problem statements for *subscribed* hackathons are pushed to
    their chat ids (deduped via Announcement.noticed_at).
    """
    init_db()
    counts: dict[str, int] = {}
    notifications: list[tuple[int, str]] = []
    for adapter in enabled_adapters():
        try:
            results = await adapter.fetch(limit=200)
        except NotImplementedError:
            continue  # stub adapter not built yet
        except Exception as exc:
            log.warning("scrape %s failed: %r", adapter.name, exc)
            with session_scope() as s:
                s.add(ScrapeRun(source=adapter.name, status="error", message=repr(exc)))
            continue
        with session_scope() as s:
            for h in results:
                row, new_anns = _upsert_one(s, adapter.name, h)
                if not new_anns:
                    continue
                chat_ids = [
                    sub.chat_id
                    for sub in s.query(Subscription).filter_by(hackathon_id=row.id).all()
                ]
                for ann in new_anns:
                    ann.hackathon_id = row.id
                    s.add(ann)
                    if ann.noticed_at is None:
                        ann.noticed_at = now_utc()
                        for chat in chat_ids:
                            notifications.append((chat, announcement_text(row, ann)))
            s.add(ScrapeRun(source=adapter.name, status="ok", count=len(results)))
        counts[adapter.name] = len(results)
        log.info("scraped %s: %d records", adapter.name, len(results))

    for chat_id, text in notifications:
        try:
            await send_message(chat_id, text)
        except Exception as exc:
            log.warning("announcement to chat %s failed: %r", chat_id, exc)
    return counts


# --------------------------------------------------------------------------
# Deadline reminders
# --------------------------------------------------------------------------
def due_reminders(session, today: date) -> list[dict]:
    """Which registered subscriptions hit a lookahead day today (not yet announced).

    Lookahead days are per-chat: a ChatPref override (Settings tab) wins over the
    config default, so each user controls their own reminder lead-time.
    """
    settings = get_settings()
    default_lookaheads = set(settings.reminder_lookahead_days)
    lookahead_cache: dict[int, set[int]] = {}

    def _for_chat(chat_id: int) -> set[int]:
        if chat_id not in lookahead_cache:
            pref = session.get(ChatPref, chat_id)
            days = default_lookaheads
            if pref and pref.reminder_lookahead_days:
                try:
                    parsed = {int(x) for x in pref.reminder_lookahead_days.split(",") if x.strip()}
                    if parsed:
                        days = parsed
                except ValueError:
                    pass  # corrupt pref — use the config default
            lookahead_cache[chat_id] = days
        return lookahead_cache[chat_id]

    subs = (
        session.query(Subscription)
        .options(joinedload(Subscription.hackathon))
        .filter(Subscription.is_registered.is_(True))
        .all()
    )
    due: list[dict] = []
    for sub in subs:
        h = sub.hackathon
        if h is None:
            continue
        lookaheads = _for_chat(sub.chat_id)
        for kind, dt in (("registration", h.registration_deadline), ("submission", h.submission_deadline)):
            if dt is None:
                continue
            local_dt = fmt.to_local(dt, settings.timezone)
            remaining = (local_dt.date() - today).days
            if remaining not in lookaheads:
                continue
            target = local_dt.date()
            already = (
                session.query(ReminderLog)
                .filter_by(subscription_id=sub.id, kind=kind, lookahead_days=remaining, target_date=target)
                .first()
            )
            if already:
                continue
            due.append(
                {
                    "sub": sub,
                    "hackathon": h,
                    "kind": kind,
                    "days": remaining,
                    "deadline": dt,
                    "target": target,
                }
            )
    return due


def reminder_text(item: dict, tzname: str) -> str:
    h = item["hackathon"]
    label = "Registration" if item["kind"] == "registration" else "Submission"
    when = "today!" if item["days"] == 0 else f"{item['days']} days away"
    lines = [
        f"⏰ <b>{fmt.escape_html(h.title)}</b>",
        f"{label} deadline: {fmt.fmt_dt(item['deadline'], tzname)} ({when})",
        f"🔗 <a href='{fmt.escape_html(h.url)}'>Open</a>",
    ]
    return "\n".join(lines)


async def send_deadline_reminders() -> None:
    """Daily job: send due reminders, recording them so restarts never double-send."""
    init_db()
    settings = get_settings()
    tz = settings.timezone
    today = fmt.to_local(now_utc(), tz).date()
    with session_scope() as s:
        due = due_reminders(s, today)

    sent = 0
    for item in due:
        try:
            await send_message(item["sub"].chat_id, reminder_text(item, tz))
        except Exception as exc:
            log.warning("reminder to chat %s failed: %r", item["sub"].chat_id, exc)
            continue
        with session_scope() as s:
            s.add(
                ReminderLog(
                    subscription_id=item["sub"].id,
                    chat_id=item["sub"].chat_id,
                    kind=item["kind"],
                    lookahead_days=item["days"],
                    target_date=item["target"],
                )
            )
        sent += 1
    if due:
        log.info("sent %d deadline reminder(s)", sent)