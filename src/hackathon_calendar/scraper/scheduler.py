"""APScheduler wiring: runs the jobs on a dedicated thread + event loop.

A separate thread keeps the scheduler independent of the Telegram bot's
long-polling loop, so either can be started alone (scripts/run_scraper.py,
scripts/run.py) without lifecycle coupling.
"""
import asyncio
import logging
import threading
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from ..core.config import get_settings
from .jobs import scrape_all, send_deadline_reminders

log = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None
_thread: threading.Thread | None = None


def start_scheduler() -> None:
    """Start the background scheduler once. Idempotent."""
    global _scheduler, _thread
    if _scheduler is not None:
        return
    settings = get_settings()
    loop = asyncio.new_event_loop()
    scheduler = AsyncIOScheduler(event_loop=loop, timezone=ZoneInfo(settings.timezone))

    scheduler.add_job(
        scrape_all,
        "interval",
        minutes=settings.discovery_interval_minutes,
        id="scrape_all",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.add_job(
        send_deadline_reminders,
        "cron",
        hour=settings.deadline_check_hour,
        minute=settings.deadline_check_minute,
        id="deadline_reminders",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )

    scheduler.start()
    thread = threading.Thread(target=loop.run_forever, daemon=True, name="hackathon-scheduler")
    thread.start()
    _scheduler, _thread = scheduler, thread
    log.info(
        "scheduler started: scrape every %d min; daily reminders at %02d:%02d %s",
        settings.discovery_interval_minutes,
        settings.deadline_check_hour,
        settings.deadline_check_minute,
        settings.timezone,
    )


def stop_scheduler() -> None:
    global _scheduler, _thread
    if _scheduler is None:
        return
    _scheduler.shutdown(wait=False)
    _scheduler, _thread = None, None