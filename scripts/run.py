"""Dev runner: init DB, start the scheduler thread, then the Telegram bot.

Usage:  uv run python scripts/run.py
"""
import logging

from hackathon_calendar.bot.main import run_bot_blocking
from hackathon_calendar.core.db import init_db
from hackathon_calendar.scraper.scheduler import start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def main() -> None:
    init_db()
    start_scheduler()
    print("Scheduler started. Starting bot (long-polling). Press Ctrl+C to stop.")
    run_bot_blocking()


if __name__ == "__main__":
    main()