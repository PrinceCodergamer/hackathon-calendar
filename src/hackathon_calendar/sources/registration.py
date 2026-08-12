"""Registration-sync: mark the user's registered hackathons from their platform sessions.

Flow (session-cookie route):
  1. User logs into a platform once in their own browser — `scripts/capture_session.py`
     opens a *headed* browser for that, and saves the logged-in session (Playwright
     storage_state) to data/sessions/<source>.json. The bot never receives a password.
  2. `sync_registrations()` loads that session, opens the platform's "my registered / my
     hackathons / my applications" page inside the same authenticated context, and scrapes
     the hackathon links on it.
  3. Each link is normalized and matched against the DB's Hackathon rows for that source
     (Gaha-on-slug extracted from the URL, then normalized-title fallback).
  4. Matches become Subscription(chat_id, hackathon_id, is_registered=True) — the existing
     deadline/announcement reminders then fire for exactly those.

Endpoints/selectors per platform can drift: they are kept as `_REG_PAGE` / `_LINK_RE`
constants, each tagged `# VERIFY` — visited and confirmed against a live session in task R3.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from ..core.config import get_settings
from ..core.models import Hackathon, Subscription

# Directory holding per-platform saved login sessions (git-ignored). Resolved
# from settings so the cloud container can pin it to the persistent volume
# (SESSIONS_DIR=/data/sessions) — a hardcoded relative path would land inside
# the container's writable layer and be wiped on every redeploy.
SESSIONS_DIR = Path(get_settings().sessions_dir)

# The "my registered" page to open per source, once the session is loaded. `# VERIFY` rows
# are best-guess and MUST be confirmed against a real login before the source is trusted.
_REG_PAGE = {
    "unstop": "https://www.unstop.com/account/hackathons",  # VERIFY
    "devpost": "https://devpost.com/me/hackathons",  # VERIFY
    "devfolio": "https://devfolio.co/me/applications",  # VERIFY
    "commudle": "https://www.commudle.com/me/hackathons",  # VERIFY
}

# Which link shapes on the registered page identify a hackathon detail page.
# Characters before these markers are a slug we can match against DB rows.
_LINK_MARKERS: dict[str, tuple[str, ...]] = {
    "unstop": ("/hackathons/", "/competitions/"),
    "devpost": ("/hackathons/", "/hackathons?status="),
    "devfolio": ("/hackathons/",),
    "commudle": ("/hackathons/",),
}


def _session_path(source: str) -> Path:
    if not source.isalnum():
        raise ValueError(f"Unsafe session key {source!r}")
    return SESSIONS_DIR / f"{source}.json"


def session_exists(source: str) -> bool:
    return _session_path(source).exists()


def _slug_from_url(url: str) -> str | None:
    """Best-effort slug = final path segment, URL-decoded, lowercased."""
    url = url.split("?", 1)[0].split("#", 1)[0].rstrip("/")
    seg = url.rsplit("/", 1)[-1]
    seg = re.sub(r"[^A-Za-z0-9._-]", "", seg)
    return seg.lower() or None


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


@dataclass(frozen=True)
class RegisteredHit:
    """One hackathon found on the user's registered page."""

    title: str
    url: str
    slug: str | None = None
    matched_hackathon_id: int | None = None
    reason: str = "unmatched"


@dataclass
class SyncReport:
    """Summary of a sync run for one source."""

    source: str
    chat_id: int
    hits: list[RegisteredHit] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    pages_visited: list[str] = field(default_factory=list)

    @property
    def matched(self) -> list[RegisteredHit]:
        return [h for h in self.hits if h.matched_hackathon_id is not None]

    @property
    def unmatched(self) -> list[RegisteredHit]:
        return [h for h in self.hits if h.matched_hackathon_id is None]


def _match_hackathon(session, source: str, title: str, slug: str | None) -> Hackathon | None:
    """Try slug/a-purpose URL match first, then title-text match, against this source."""
    q = session.query(Hackathon).filter(Hackathon.source == source)

    if slug:
        for row in q.filter(Hackathon.url.ilike(f"%{slug}%")).all():
            return row
        for row in q.filter(Hackathon.source_id == slug).all():
            return row

    if title:
        t = _norm_title(title)
        if not t:
            return None
        for row in q.all():
            if _norm_title(row.title) == t:
                return row
    return None


def parse_page_links(source: str, html: str) -> list[tuple[str, str]]:
    """(title, url) pairs extracted from a rendered registered page."""
    markers = _LINK_MARKERS.get(source, ())
    out: list[tuple[str, str]] = []
    # Simple anchor scan is enough for the registrations pages we target (a tags).
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S):
        url, inner = m.group(1), m.group(2)
        if not markers or any(mk in url for mk in markers):
            title = re.sub(r"<[^>]+>", " ", inner)
            title = re.sub(r"\s+", " ", title).strip()
            if title:
                out.append((title, url))
    return out


def sync_registrations(source: str, chat_id: int) -> SyncReport:
    """Load source's saved session and mark matched rows registered for chat_id.

    Compatible with calling from both the CLI (sync_registrations.py) and the bot.
    Raises FileNotFoundError when no session was captured yet.
    """
    from playwright.sync_api import sync_playwright

    session = _session_path(source)
    if not session.exists():
        raise FileNotFoundError(
            f"No session for {source!r}. Run scripts/capture_session.py --source {source} first."
        )

    report = SyncReport(source=source, chat_id=chat_id)
    url = _REG_PAGE[source]
    report.pages_visited.append(url)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            context = browser.new_context(storage_state=str(session))
            page = context.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                html = page.content()
            except Exception as exc:  # noqa: BLE001 - report, don't crash the sync
                report.errors.append(f"load {url}: {exc}")
                return report

            hits = parse_page_links(source, html)
            from ..core.db import session_scope

            seen_ids: set[int] = set()
            with session_scope() as s:
                for title, link in hits:
                    slug = _slug_from_url(link)
                    h = _match_hackathon(s, source, title, slug)
                    if h is not None and h.id in seen_ids:
                        continue  # same hackathon matched again via another link
                    hit = RegisteredHit(title=title, url=link, slug=slug)
                    if h is not None:
                        seen_ids.add(h.id)
                        sub = (
                            s.query(Subscription)
                            .filter_by(chat_id=chat_id, hackathon_id=h.id)
                            .first()
                        )
                        if sub is None:
                            s.add(
                                Subscription(
                                    chat_id=chat_id, hackathon_id=h.id, is_registered=True
                                )
                            )
                        else:
                            sub.is_registered = True
                        hit = RegisteredHit(
                            title=title,
                            url=link,
                            slug=slug,
                            matched_hackathon_id=h.id,
                            reason="matched",
                        )
                    report.hits.append(hit)
        finally:
            browser.close()
    return report