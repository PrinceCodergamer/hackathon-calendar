"""Unstop adapter — uses the public JSON endpoint the site's SPA calls.

Confirmed live (2026-08): GET https://www.unstop.com/api/public/opportunity/search
  with query `opportunity=hackathons&per_page=N&page=P` returns
    { "data": { "current_page": N, "per_page": 20, "total": M,
                "data": [ {id, title, public_url, seo_url, status,
                           start_date, end_date, region, overall_prizes,
                           regnRequirements: {start_regn_dt, end_regn_dt}, ...}] } }

Registration deadline is `regnRequirements.end_regn_dt`; submission deadline is
not separately exposed, so `end_date` is the best available "must be done by".
Skip `FINISHED`/`CANCELLED` records so the DB only holds live/upcoming ones.
"""
from datetime import datetime, timezone

import httpx

from ..core.parsing import strip_html
from .base import BaseAdapter, ScrapedHackathon
from .registry import register

BASE_URL = "https://www.unstop.com/api/public/opportunity/search"
PER_PAGE = 50
SKIP_STATUS = {"FINISHED", "CANCELLED", "DRAFT", "INACTIVE"}


def _iso_to_utc(value: str | None) -> datetime | None:
    """'2026-08-21T00:00:00+05:30' -> naive UTC datetime (or None)."""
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
class UnstopAdapter(BaseAdapter):
    name = "unstop"

    async def fetch(self, limit: int = 200) -> list[ScrapedHackathon]:
        out: list[ScrapedHackathon] = []
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            page = 1
            while len(out) < limit:
                resp = await client.get(
                    BASE_URL,
                    params={"opportunity": "hackathons", "per_page": PER_PAGE, "page": page},
                    headers={"Accept": "application/json"},
                )
                resp.raise_for_status()
                data = resp.json() or {}
                top = data.get("data") or {}
                items = top.get("data") or []
                if not items:
                    break
                for item in items:
                    parsed = self._parse(item)
                    if parsed is not None:
                        out.append(parsed)
                total = top.get("total") or 0
                if page * PER_PAGE >= total:
                    break
                page += 1
        return out[:limit]

    @staticmethod
    def _parse(item: dict) -> ScrapedHackathon | None:
        status = (item.get("status") or "").upper()
        if status in SKIP_STATUS:
            return None
        regn = item.get("regnRequirements") or {}
        deadline = _iso_to_utc(regn.get("end_regn_dt")) or _iso_to_utc(item.get("end_date"))
        end = _iso_to_utc(item.get("end_date"))
        start = _iso_to_utc(item.get("start_date"))
        org = (item.get("organisation") or {}).get("name")
        title = strip_html(item.get("title")) or "Untitled"
        return ScrapedHackathon(
            source_id=str(item.get("id") or item.get("public_url")),
            title=title,
            url=item.get("seo_url") or f"https://unstop.com/{item.get('public_url', '')}",
            registration_deadline=deadline,
            submission_deadline=end,
            start_date=start,
            end_date=end,
            prizes={"text": strip_html(item.get("overall_prizes"))}
            if item.get("overall_prizes")
            else None,
            location=(item.get("location") or "").strip() or None,
            mode="online"
            if (item.get("region") or "").lower() == "online"
            else "offline"
            if (item.get("region") or "").lower() == "offline"
            else None,
            extra={
                "organization_name": org,
                "register_count": item.get("registerCount"),
                "region": item.get("region"),
            },
        )