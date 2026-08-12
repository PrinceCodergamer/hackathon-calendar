"""Commudle adapter — public JSON API the site's own SPA calls.

Confirmed live (2026-08): GET https://json.commudle.com/api/v2/hackathons/public/all_hackathons
  with query `when=future&limit=N` (and optional `after=<cursor>`) returns

    { "data": { "total": M,
                "page_info": { has_previous_page, has_next_page, start_cursor, end_cursor },
                "page": [ { "cursor": "...", "data": {
                     id, name, slug, start_date, end_date, hackathon_location_type,
                     total_prize_amount {"USD": ...}, tagline, status, participate_types,
                     max/min_number_of_teammates, number_of_participants,
                     interested_members_count, community: {name, slug},
                     description, banner_image, ... } } ] } }

The endpoint is PUBLIC — no cookie/token needed, just a browser-like User-Agent.
`when=future` is the only working value (past works; ongoing/all/upcoming 500).
Pagination is cursor-based via `after=<end_cursor>`.
Commudle exposes no registration deadline; submission window end (`end_date`)
is the best available "must be done by".
"""
from datetime import datetime, timezone

import httpx

from ..core.parsing import strip_html
from .base import BaseAdapter, ScrapedHackathon
from .registry import register

BASE_URL = "https://json.commudle.com/api/v2/hackathons/public/all_hackathons"
PER_PAGE = 50
WHEN = "future"
SKIP_STATUS = {"draft", "cancelled", "closed"}


def _iso_to_utc(value: str | None) -> datetime | None:
    """'2026-08-25T19:30:00.000+01:00' -> naive UTC datetime (or None)."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


@register
class CommudleAdapter(BaseAdapter):
    name = "commudle"

    async def fetch(self, limit: int = 100) -> list[ScrapedHackathon]:
        out: list[ScrapedHackathon] = []
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            cursor = None
            while len(out) < limit:
                params = {"when": WHEN, "limit": PER_PAGE}
                if cursor:
                    params["after"] = cursor
                resp = await client.get(
                    BASE_URL,
                    params=params,
                    headers={
                        "Accept": "application/json",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
                    },
                )
                resp.raise_for_status()
                data = resp.json() or {}
                top = data.get("data") or {}
                items = top.get("page") or []
                if not items:
                    break
                for item in items:
                    parsed = self._parse(item)
                    if parsed is not None:
                        out.append(parsed)
                info = top.get("page_info") or {}
                if not info.get("has_next_page") or not info.get("end_cursor"):
                    break
                cursor = info["end_cursor"]
            return out[:limit]

    @staticmethod
    def _parse(item: dict) -> ScrapedHackathon | None:
        dd = item.get("data") or {}
        status = (dd.get("status") or "").lower()
        if status and status in SKIP_STATUS:
            return None
        title = strip_html(dd.get("name")) or "Untitled"
        prizes_raw = dd.get("total_prize_amount") or {}
        prizes = None
        if prizes_raw:
            prizes = {"text": ", ".join(f"{v} {k}" for k, v in prizes_raw.items())}
        return ScrapedHackathon(
            source_id=str(dd.get("id")),
            title=title.strip(),
            url=f"https://www.commudle.com/hackathons/{dd.get('slug', '')}"
            if dd.get("slug")
            else "https://www.commudle.com/hackathons",
            submission_deadline=_iso_to_utc(dd.get("end_date")),
            start_date=_iso_to_utc(dd.get("start_date")),
            end_date=_iso_to_utc(dd.get("end_date")),
            prizes=prizes,
            location=None,  # community object carries no physical address
            mode=dd.get("hackathon_location_type") or None,  # online | offline | hybrid
            extra={
                "organizer": (dd.get("community") or {}).get("name"),
                "expected_participants": dd.get("number_of_participants"),
                "interested_count": dd.get("interested_members_count"),
                "tag": (dd.get("tagline") or "").strip(),
                "team_size": (
                    f"{dd.get('min_number_of_teammates')}–{dd.get('max_number_of_teammates')}"
                    if dd.get("min_number_of_teammates") and dd.get("max_number_of_teammates")
                    else None
                ),
            },
        )