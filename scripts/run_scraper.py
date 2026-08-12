"""One-shot scrape runner: exercises adapters against the live sources.

Usage:
  uv run python scripts/run_scraper.py --source devpost
  uv run python scripts/run_scraper.py --dry-run        # don't persist, just print
  uv run python scripts/run_scraper.py                   # all enabled sources, persist
"""
import argparse
import asyncio

from hackathon_calendar.core.db import init_db, session_scope
from hackathon_calendar.core.models import ScrapeRun
from hackathon_calendar.core.upsert import upsert_hackathon
from hackathon_calendar.sources.registry import enabled_adapters, get_adapter


def _row(h) -> str:
    reg = h.registration_deadline.strftime("%Y-%m-%d %H:%M") if h.registration_deadline else "-"
    sub = h.submission_deadline.strftime("%Y-%m-%d %H:%M") if h.submission_deadline else "-"
    return f"[{h.source_id}] {h.title} | reg={reg} | sub={sub}\n        {h.url}"


async def run(name: str | None, dry_run: bool, limit: int) -> None:
    init_db()
    adapters = [get_adapter(name)] if name else enabled_adapters()
    if not adapters:
        print("No adapters enabled — check SRC_* in .env")
        return
    print(f"Running {len(adapters)} adapter(s): {[a.name for a in adapters]}")
    for adapter in adapters:
        try:
            results = await adapter.fetch(limit=limit)
        except NotImplementedError as exc:
            print(f"  {adapter.name}: skipped — {exc}")
            continue
        except Exception as exc:
            print(f"  {adapter.name}: ERROR {exc!r}")
            with session_scope() as s:
                s.add(ScrapeRun(source=adapter.name, status="error", message=repr(exc)))
            continue

        if not dry_run:
            with session_scope() as s:
                for h in results:
                    upsert_hackathon(
                        s,
                        adapter.name,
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
                s.add(ScrapeRun(source=adapter.name, status="ok", count=len(results)))
        if dry_run:
            for h in results:
                print(f"  {_row(h)}")
        print(f"  {adapter.name}: {len(results)} records ({'dry-run' if dry_run else 'stored'})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape hackathon sources and store to DB")
    parser.add_argument("--source", default=None, help="run a single adapter by name")
    parser.add_argument("--dry-run", action="store_true", help="print records without storing")
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    asyncio.run(run(args.source, args.dry_run, args.limit))


if __name__ == "__main__":
    main()