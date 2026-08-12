"""Devpost adapter — uses the public JSON endpoint the site itself calls.

Confirmed response shape (2026-08):
  { "hackathons": [ {id, title, url, open_state, submission_period_dates,
                     displayed_location:{location}, prize_amount:'$<span>...'},
                     ... ],
    "meta": { "total_count": N, "per_page": M } }
Devpost does not expose a separate registration deadline — the submission window
end is the best available "must be done by" date; registration is open alongside
submissions on Devpost.
"""
import httpx

from ..core.parsing import parse_date_range, parse_money
from .base import BaseAdapter, ScrapedHackathon
from .registry import register

BASE_URL = "https://devpost.com/api/hackathons"
PER_PAGE = 25
STATUSES = ("upcoming", "open")


@register
class DevpostAdapter(BaseAdapter):
    name = "devpost"

    async def fetch(self, limit: int = 100) -> list[ScrapedHackathon]:
        out: list[ScrapedHackathon] = []
        async with httpx.AsyncClient(timeout=25) as client:
            for status in STATUSES:
                out.extend(await self._fetch_status(client, status, limit))
        return out

    async def _fetch_status(
        self, client: httpx.AsyncClient, status: str, limit: int
    ) -> list[ScrapedHackathon]:
        items: list[ScrapedHackathon] = []
        page = 1
        while len(items) < limit:
            resp = await client.get(
                BASE_URL,
                params={"status": status, "page": page, "per_page": PER_PAGE},
            )
            resp.raise_for_status()
            data = resp.json() or {}
            chunk = data.get("hackathons") or []
            if not chunk:
                break
            items.extend(self._parse(item) for item in chunk)
            total = data.get("_meta", {}).get("total_count", 0) or data.get("meta", {}).get("total_count", 0)
            if page * PER_PAGE >= total:
                break
            page += 1
        return items[:limit]

    @staticmethod
    def _parse(item: dict) -> ScrapedHackathon:
        title = (item.get("title") or "Untitled").strip()
        url = item.get("url") or ""
        loc = (item.get("displayed_location") or {}).get("location")
        start, end = parse_date_range(item.get("submission_period_dates"))
        prize = parse_money(item.get("prize_amount"))
        return ScrapedHackathon(
            source_id=str(item.get("id") or url),
            title=title,
            url=url,
            start_date=start,
            end_date=end,
            submission_deadline=end,
            registration_deadline=None,
            prizes={"amount": prize} if prize else None,
            location=loc,
            mode="online" if loc and "online" in loc.lower() else None,
            extra={
                "organization_name": item.get("organization_name"),
                "open_state": item.get("open_state"),
            },
        )