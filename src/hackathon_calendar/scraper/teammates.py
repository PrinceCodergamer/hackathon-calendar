"""Best-effort teammate extraction from hackathon detail pages.

Used by the dashboard's "Auto-find team ↗" button. Only runs when a saved
session exists for the source (so the fetch is authenticated where needed),
and **never hard-fails**: any parse trouble returns `[]` rather than raising,
so a platform markup change can't break the calendar.

Each selector here is tagged `# VERIFY` — like the source adapters, these
depend on platform markup and must be re-checked against a live page when a
source stops yielding teammates.
"""
from __future__ import annotations

import logging

from ..core.db import session_scope
from ..core.models import Hackathon
from ..sources.registration import _session_path

log = logging.getLogger(__name__)

# (name, role) tuples — the contract both the scraper and the join-table write.
TeammateScrape = tuple[str, str | None]


def extract_teammates(source: str, html: str) -> list[TeammateScrape]:
    """Parse teammate (name, role) pairs out of a hackathon detail page.

    Pure function (unit-testable); `[]` when nothing is recognizable.
    """
    if source == "devpost":
        return _extract_devpost(html)
    if source == "devfolio":
        return _extract_devfolio(html)
    if source == "unstop":
        return _extract_unstop(html)
    if source == "commudle":
        return _extract_commudle(html)
    return []


# ---------------------------------------------------------------------------
# Devpost — your submitted team's roster block (data-member rows). # VERIFY
# ---------------------------------------------------------------------------
def _extract_devpost(html: str) -> list[TeammateScrape]:
    import re

    out: list[TeammateScrape] = []
    # Devpost team cards: <div class="member" ...>Name</div> or a JSON "team" array.
    for m in re.finditer(r"class=\"member[^\"]*\"[^>]*>\s*([^<]+?)\s*<", html, re.I):
        name = _clean(m.group(1))
        if name and name not in [n for n, _ in out]:
            out.append((name, None))
    # Sometimes the roster is a JSON blob on the page (teams for your submission).
    import json

    for m in re.finditer(r"\"members\"\s*:\s*\[(.*?)\]", html, re.I | re.S):
        for am in re.finditer(r"\"name\"\s*:\s*\"([^\"]+)\"", m.group(1)):
            name = _clean(am.group(1))
            if name and name not in [n for n, _ in out]:
                out.append((name, None))
    return out


# ---------------------------------------------------------------------------
# Devfolio — application/profile markup. # VERIFY
# ---------------------------------------------------------------------------
def _extract_devfolio(html: str) -> list[TeammateScrape]:
    import re

    out: list[TeammateScrape] = []
    # Team members are often rendered as <div class="ant-avatar …"> Name </div>
    # or <span class="member-name">…</span>. Accept a small set of markers.
    for m in re.finditer(r'class="[^"]*(?:member|teammate|team)[^"]*"[^>]*>\s*([^<>]+?)\s*<', html, re.I):
        name = _clean(m.group(1))
        if name and len(name) <= 60 and name not in [n for n, _ in out]:
            out.append((name, None))
    return out


# ---------------------------------------------------------------------------
# Unstop — registrations often expose a team list in JSON state. # VERIFY
# ---------------------------------------------------------------------------
def _extract_unstop(html: str) -> list[TeammateScrape]:
    import re

    out: list[TeammateScrape] = []
    # Look for a JSON "teamMembers"/"members"/"participants" array.
    for key in ("teamMembers", "team_members", "participants", "members"):
        for m in re.finditer(rf'"{key}"\s*:\s*\[(.*?)\]', html, re.I | re.S):
            for am in re.finditer(r'"full_name"\s*:\s*"([^"]+)"', m.group(1)):
                name = _clean(am.group(1))
                if name and name not in [n for n, _ in out]:
                    out.append((name, None))
    return out


# ---------------------------------------------------------------------------
# Commudle — detail page social/community mentions. # VERIFY
# ---------------------------------------------------------------------------
def _extract_commudle(html: str) -> list[TeammateScrape]:
    # Commudle is community-driven; hackathon detail pages rarely list a user's
    # own team roster publicly. Keep an explicit, clearly-empty parser so the
    # contract is uniform and the button degrades gracefully.
    return []


def _clean(value: str) -> str:
    return " ".join(value.split()).strip()


def scrape_teammates(source: str, hackathon_id: int) -> list[TeammateScrape]:
    """Fetch the hackathon detail page (authenticated by saved session) and parse it.

    Never raises: returns what it found, `[]` otherwise. Only attempts when a
    session exists for the source — otherwise we'd be scraping as anonymous,
    which is both lower-value and closer to ToS lines.
    """
    from playwright.sync_api import sync_playwright

    session = _session_path(source)
    if not session.exists():
        return []

    with session_scope() as s:
        h = s.query(Hackathon).get(hackathon_id)
        if h is None or not h.url:
            return []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            context = browser.new_context(storage_state=str(session))
            page = context.new_page()
            try:
                page.goto(h.url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                html = page.content()
            except Exception as exc:  # noqa: BLE001
                log.warning("teammate scrape load failed for %s #%s: %r", source, hackathon_id, exc)
                return []
            return extract_teammates(source, html)
        finally:
            browser.close()