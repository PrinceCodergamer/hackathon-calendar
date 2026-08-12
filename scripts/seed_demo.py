"""Insert demo hackathons with near deadlines so you can test reminders without scraping.

Usage:  uv run python scripts/seed_demo.py
"""
from datetime import timedelta

from hackathon_calendar.core.config import get_settings
from hackathon_calendar.core.db import init_db, session_scope
from hackathon_calendar.core.upsert import upsert_hackathon
from hackathon_calendar.core.util.time import now_utc

DEMOS = [
    {
        "source": "devpost",
        "source_id": "demo-reg-tomorrow",
        "title": "[Demo] Registration ends tomorrow",
        "url": "https://devpost.com",
        "registration_deadline": now_utc() + timedelta(days=1),
        "submission_deadline": now_utc() + timedelta(days=14),
        "location": "Online",
        "mode": "online",
    },
    {
        "source": "devfolio",
        "source_id": "demo-sub-3d",
        "title": "[Demo] Submission in 3 days",
        "url": "https://devfolio.co",
        "registration_deadline": now_utc() - timedelta(days=2),
        "submission_deadline": now_utc() + timedelta(days=3),
        "location": "Bengaluru, India",
        "mode": "offline",
    },
]


def main() -> None:
    init_db()
    with session_scope() as s:
        for fields in DEMOS:
            upsert_hackathon(s, fields.pop("source"), fields.pop("source_id"), **fields)
    print(f"Seeded {len(DEMOS)} demo hackathons -> {get_settings().database_path}")


if __name__ == "__main__":
    main()