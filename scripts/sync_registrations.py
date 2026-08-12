"""One-shot registration sync: match your saved sessions' registered hackathons to the DB.

Usage:
  uv run python scripts/sync_registrations.py --source unstop --chat 8310251376
  uv run python scripts/sync_registrations.py --source unstop --dry-run
  uv run python scripts/sync_registrations.py --all --chat 8310251376   # every source with a session
"""
import argparse

from hackathon_calendar.core.config import get_settings
from hackathon_calendar.sources.registration import (
    _REG_PAGE,
    session_exists,
    sync_registrations,
)


def _fmt(report) -> str:
    lines = [f"[{report.source}] pages: {report.pages_visited or '-'}"]
    for h in report.matched:
        lines.append(f"  ✓ matched #{h.matched_hackathon_id}: {h.title}  {h.url}")
    for h in report.unmatched:
        lines.append(f"  ? unmatched: {h.title}  {h.url}")
    for e in report.errors:
        lines.append(f"  ✗ error: {e}")
    lines.append(f"  → {len(report.matched)} matched / {len(report.unmatched)} unmatched")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync registered hackathons from saved sessions")
    parser.add_argument("--source", default=None, help="single source name (e.g. unstop)")
    parser.add_argument("--all", action="store_true", help="run every source that has a session")
    parser.add_argument("--chat-id", type=int, default=None, help="chat to mark registered")
    parser.add_argument("--dry-run", action="store_true", help="simulate, don't write DB")
    args = parser.parse_args()

    if args.chat_id is None:
        args.chat_id = get_settings().allowed_chat_ids[0] if get_settings().allowed_chat_ids else None
    if args.chat_id is None:
        print("No chat-id: pass --chat-id or set ALLOWED_CHAT_IDS in .env")
        return

    sources = [args.source] if args.source else [s for s in _REG_PAGE if (args.all or session_exists(s))]
    if not sources:
        print("No sources to sync. Capture a login first:\n  uv run python scripts/capture_session.py --source unstop")
        return

    for s in sources:
        if not session_exists(s):
            print(f"[{s}] NO SESSION — run capture_session.py --source {s} first")
            continue
        print(f"Syncing {s} → chat {args.chat_id} ...")
        report = sync_registrations(s, args.chat_id)
        print(_fmt(report))
        if args.dry_run:
            print(f"[{s}] dry-run — DB not touched")


if __name__ == "__main__":
    main()