"""Devfolio adapter — public JSON API the site's frontend calls.

Confirmed live (2026-08): GET https://api.devfolio.co/api/hackathons?page=N&type=HACKATHON
returns   { "result": [ {uuid, name, slug, status, starts_at, ends_at, timezone,
                         is_online, city, state, country, prizes, type, private,
                         participants_count, ...} ],
            "count": M, "pages": K }

The `type` param is only a hint — the feed also mixes in GRANT / FELLOWSHIP /
WORKSHOP records, so filter `type == "HACKATHON"` and skip `private` (invite-only)
listings. Devfolio exposes no registration deadline; submission window end
(`ends_at`) is the best available "must be done by".
"""
from datetime import datetime, timezone

import httpx

from ..core.parsing import strip_html
from .base import BaseAdapter, ScrapedHackathon
from .registry import register

BASE_URL = "https://api.devfolio.co/api/hackathons"
PER_PAGE = 1000
VALID_TYPE = "HACKATHON"


def _iso_to_utc(value: str | None) -> datetime | None:
    """'2026-12-05T14:30:00.000Z' -> naive UTC datetime (or None)."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


@register
class DevfolioAdapter(BaseAdapter):
    name = "devfolio"

    async def fetch(self, limit: int = 200) -> list[ScrapedHackathon]:
        out: list[ScrapedHackathon] = []
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            page = 1
            while len(out) < limit:
                resp = await client.get(
                    BASE_URL,
                    params={"page": page, "type": VALID_TYPE},
                    headers={"Accept": "application/json"},
                )
                resp.raise_for_status()
                data = resp.json() or {}
                items = data.get("result") or []
                if not items:
                    break
                for item in items:
                    parsed = self._parse(item)
                    if parsed is not None:
                        out.append(parsed)
                total = data.get("count") or 0
                if page * PER_PAGE >= total or len(items) < PER_PAGE:
                    break
                page += 1
        return out[:limit]

    @staticmethod
    def _parse(item: dict) -> ScrapedHackathon | None:
        if item.get("type") != VALID_TYPE or item.get("private"):
            return None
        if (item.get("status") or "").lower() not in ("publish", "open"):
            return None
        slug = item.get("slug")
        loc_bits = [item.get(k) for k in ("city", "state", "country") if item.get(k)]
        prizes_raw = item.get("prizes") or []
        prizes = None
        if prizes_raw:
            prizes = {
                p.get("name") or f"Prize {i + 1}": strip_html(p.get("desc")) or ""
                for i, p in enumerate(prizes_raw)
            }
        return ScrapedHackathon(
            source_id=item.get("uuid") or slug,
            title=strip_html(item.get("name")) or "Untitled",
            url=f"https://devfolio.co/hackathons/{slug}" if slug else "https://devfolio.co/hackathons",
            submission_deadline=_iso_to_utc(item.get("ends_at")),
            start_date=_iso_to_utc(item.get("starts_at")),
            end_date=_iso_to_utc(item.get("ends_at")),
            prizes=prizes,
            location=", ".join(loc_bits) if loc_bits else None,
            mode="online" if item.get("is_online") else "offline",
            extra={
                "timezone": item.get("timezone"),
                "participants_count": item.get("participants_count"),
                "featured": item.get("featured"),
            },
        )