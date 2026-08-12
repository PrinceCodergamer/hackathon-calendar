"""Shared parsing helpers used by source adapters (dates, money, HTML text)."""
import re
from datetime import datetime
from html import unescape

from bs4 import BeautifulSoup
from dateutil import parser as dateutil_parser

MONTHS = {
    "jan", "feb", "mar", "apr", "may", "jun",
    "jul", "aug", "sep", "oct", "nov", "dec",
}
_YEAR_RE = re.compile(r"\d{4}")
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str | None) -> str | None:
    """Turn '<span>$1,000</span>' into '$1,000'."""
    if not text:
        return text
    return unescape(_HTML_TAG_RE.sub("", text)).strip()


def _has_year(tok: str) -> bool:
    return bool(_YEAR_RE.search(tok))


def _has_month(tok: str) -> bool:
    low = tok.lower()
    return any(m in low for m in MONTHS)


def _parse_date(tok: str, year: int, context: str) -> datetime | None:
    """One date token, grafting month/year from context when missing."""
    tok = tok.strip().rstrip(",.").strip()
    if not tok:
        return None
    if not _has_month(tok):
        # e.g. end token '15, 2026' with start 'Dec 11' -> 'Dec 15, 2026'
        month = next((m for m in MONTHS if f" {m} " in f" {context.lower()} "), None)
        if month:
            day = re.search(r"\d{1,2}", tok)
            if day:
                tok = f"{month} {day.group(0)}"
    if not _has_month(tok):
        return None  # cannot infer a full date — leave deadline unknown
    if not _has_year(tok):
        tok = f"{tok} {year}" if not tok.endswith(str(year)) else tok
    try:
        return dateutil_parser.parse(tok)
    except (ValueError, OverflowError, TypeError):
        return None


def parse_date_range(text: str | None) -> tuple[datetime | None, datetime | None]:
    """Parse 'Dec 11 - 15, 2026' -> (start, end).

    Handles same-year ranges, cross-year ranges ('Nov 21, 2026 - Jan 10, 2027'),
    single dates, and day-only end tokens ('15'). Returns (None, None) when nothing
    is usable — better a missing deadline than a wrong one.
    """
    if not text:
        return None, None
    text = text.strip()
    years = _YEAR_RE.findall(text)
    fallback_year = int(years[-1]) if years else datetime.now().year

    parts = [p.strip() for p in re.split(r"\s?[-–—]\s?", text) if p.strip()]
    if not parts:
        return None, None

    if len(parts) == 1:
        dt = _parse_date(parts[0], fallback_year, parts[0])
        return dt, dt

    start_tok, end_tok = parts[0], parts[-1]
    start_year = int(_YEAR_RE.search(start_tok).group(0)) if _has_year(start_tok) else fallback_year
    end_year = int(_YEAR_RE.search(end_tok).group(0)) if _has_year(end_tok) else fallback_year
    start = _parse_date(start_tok, start_year, end_tok)
    end = _parse_date(end_tok, end_year, start_tok)
    return start, end


def parse_money(text: str | None) -> str | None:
    """Normalize a prize string like '$<span>17,575</span>' -> '$17,575' (HTML stripped)."""
    return strip_html(text)