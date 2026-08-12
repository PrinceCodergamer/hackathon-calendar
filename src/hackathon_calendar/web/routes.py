"""API routes for the dashboard PWA (Clerk-guarded).

All endpoints reuse the existing `core/db.session_scope`, `core/models` and
`core/util.time` helpers; the web layer adds only read/serialize + a few
mutations that mirror the Telegram bot's `handle_callback` semantics.
"""
from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from ..core.config import get_settings
from ..core.db import session_scope
from ..core.models import ChatPref, Hackathon, Person, Subscription
from ..core.util.time import now_utc
from .auth import WebUser, require_upload_authorization, require_user
from .people import get_or_create_person, link_teammate

WebAuth = WebUser  # alias so signatures read cleanly

router = APIRouter(prefix="/api")

View = Literal["all", "new", "registered", "upcoming"]
KIND_LABELS = {"registration": "Register by", "submission": "Submit by", "start": "Starts"}


# ---------------------------------------------------------------------------
# serializers
# ---------------------------------------------------------------------------
def _dt_iso(dt) -> str | None:
    return dt.isoformat() + "Z" if dt else None


def serialize_hackathon(h: Hackathon, user: WebAuth, session, subs: dict | None = None) -> dict:
    """Card + detail shape used across tabs (single source of truth for the UI).

    `subs` is a {(chat_id, hackathon_id): Subscription} map so list endpoints
    prefetch one query for the whole page instead of one per row (N+1). When
    omitted (single-row detail call), the per-row lookup is used.
    """
    sub = (subs or {}).get((user.chat_id, h.id))
    if sub is None and subs is None:
        sub = (
            session.query(Subscription)
            .filter_by(chat_id=user.chat_id, hackathon_id=h.id)
            .first()
        )
    return {
        "id": h.id,
        "source": h.source,
        "source_id": h.source_id,
        "title": h.title,
        "url": h.url,
        "registration_deadline": _dt_iso(h.registration_deadline),
        "submission_deadline": _dt_iso(h.submission_deadline),
        "start_date": _dt_iso(h.start_date),
        "end_date": _dt_iso(h.end_date),
        "prizes": h.prizes,
        "location": h.location,
        "mode": h.mode,
        "problem_statement_url": h.problem_statement_url,
        "tracked": sub is not None,
        "registered": bool(sub and sub.is_registered),
        "created_at": _dt_iso(h.created_at),
    }


def month_start_end(year: int, month: int) -> tuple[datetime, datetime]:
    if not 1 <= month <= 12:
        raise HTTPException(400, "month must be 1..12")
    start = datetime(year, month, 1)
    nxt = datetime(year + 1, 1, 1) if month == 12 else datetime(year, month + 1, 1)
    return start, nxt


def _effective_lookaheads(session, chat_id: int) -> list[int]:
    """Per-chat reminder lead-times (Settings override) or the config default."""
    pref = session.get(ChatPref, chat_id)
    if pref and pref.reminder_lookahead_days:
        try:
            return [int(x) for x in pref.reminder_lookahead_days.split(",") if x.strip()]
        except ValueError:
            pass  # corrupt pref — fall through to the config default
    return list(get_settings().reminder_lookahead_days)


# ---------------------------------------------------------------------------
# identity
# ---------------------------------------------------------------------------
@router.get("/me")
def api_me(user: WebAuth = Depends(require_user)) -> dict:
    with session_scope() as s:
        # Materialize: Query.values() is a one-shot generator — consuming it for
        # registrations would leave `tracked` empty on the second pass.
        subs = [
            (h, reg)
            for h, reg in s.query(Subscription)
            .filter_by(chat_id=user.chat_id)
            .values(Subscription.hackathon_id, Subscription.is_registered)
        ]
        registrations = [h for h, reg in subs if reg]
        tracked = [h for h, _ in subs]
        lookaheads = _effective_lookaheads(s, user.chat_id)
    return {
        "email": user.email,
        "name": user.name,
        "chat_id": user.chat_id,
        "registered_count": len(registrations),
        "tracked_count": len(tracked),
        "registered_hackathon_ids": registrations,
        "tracked_hackathon_ids": tracked,
        "reminder_lookahead_days": lookaheads,
    }


class PrefsIn(BaseModel):
    reminder_lookahead_days: list[int] = []


@router.put("/me/prefs")
def api_put_prefs(body: PrefsIn, user: WebAuth = Depends(require_user)) -> dict:
    """Settings tab: set the reminder lead-times for this chat ([] = config default)."""
    days = sorted({int(d) for d in body.reminder_lookahead_days if 0 <= int(d) <= 60})
    with session_scope() as s:
        pref = s.get(ChatPref, user.chat_id)
        if pref is None:
            pref = ChatPref(chat_id=user.chat_id)
            s.add(pref)
        pref.reminder_lookahead_days = ",".join(str(d) for d in days) if days else None
        pref.updated_at = now_utc()
        effective = _effective_lookaheads(s, user.chat_id)
    return {"reminder_lookahead_days": effective}


# ---------------------------------------------------------------------------
# calendar (one month of work-chips per day)
# ---------------------------------------------------------------------------
@router.get("/calendar")
def api_calendar(
    year: int,
    month: int,
    view: View = "all",
    user: WebAuth = Depends(require_user),
) -> list[dict]:
    """Day-keyed chips for a month grid.

    Each hackathon with a date in [start, end) contributes one event per date
    kind (registration_deadline / submission_deadline / start_date), tagged
    with the color category in the frontend.
    """
    start, end = month_start_end(year, month)
    with session_scope() as s:
        rows = (
            s.query(Hackathon)
            .filter(
                ((Hackathon.registration_deadline >= start) & (Hackathon.registration_deadline < end))
                | ((Hackathon.submission_deadline >= start) & (Hackathon.submission_deadline < end))
                | ((Hackathon.start_date >= start) & (Hackathon.start_date < end))
            )
            .order_by(Hackathon.registration_deadline.is_(None), Hackathon.registration_deadline)
            .all()
        )

        # Preload one query for subscription flags per chat, cheap at this scale.
        subs = {
            (sub.hackathon_id, sub.is_registered) for sub in
            s.query(Subscription).filter_by(chat_id=user.chat_id).all()
        }
        registered_ids = {sh for sh, reg in subs if reg}

        events = []
        for h in rows:
            for kind, dt in (
                ("registration", h.registration_deadline),
                ("submission", h.submission_deadline),
                ("start", h.start_date),
            ):
                if dt is None or not (start <= dt < end):
                    continue
                events.append({
                    "day": dt.date().isoformat(),  # naive UTC → frontend converts to local for month grid
                    "kind": kind,
                    "kind_label": KIND_LABELS[kind],
                    "id": h.id,
                    "source": h.source,
                    "title": h.title,
                    "registered": h.id in registered_ids,
                    "url": h.url,
                })
    return events


# ---------------------------------------------------------------------------
# hackathon list / detail
# ---------------------------------------------------------------------------
@router.get("/hackathons")
def api_hackathons(
    view: View = "all",
    q: str = "",
    source: Optional[str] = None,
    limit: int = 200,
    user: WebAuth = Depends(require_user),
) -> list[dict]:
    with session_scope() as s:
        query = s.query(Hackathon)
        if source:
            query = query.filter(Hackathon.source == source)
        if q:
            query = query.filter(Hackathon.title.ilike(f"%{q.strip()}%"))
        if view == "registered":
            sub = s.query(Subscription).filter_by(chat_id=user.chat_id)
            ids = [r.hackathon_id for r in sub.filter(Subscription.is_registered.is_(True)).all()]
            query = query.filter(Hackathon.id.in_(ids))
        elif view == "new":
            since = now_utc() - timedelta(days=get_settings().web_new_window_days)
            query = query.filter(Hackathon.created_at >= since)
        elif view == "upcoming":
            now = now_utc()
            query = query.filter(
                (Hackathon.registration_deadline >= now)
                | (Hackathon.submission_deadline >= now)
                | (Hackathon.end_date >= now)
            )
        rows = (
            query
            .order_by(Hackathon.registration_deadline.is_(None), Hackathon.registration_deadline)
            .limit(limit if limit and limit > 0 else 200)
            .all()
        )
        # One prefetch for the whole page, not one query per row (N+1).
        subs = {
            (sub.chat_id, sub.hackathon_id): sub
            for sub in s.query(Subscription).filter_by(chat_id=user.chat_id).all()
        }
        return [serialize_hackathon(h, user, s, subs) for h in rows]


@router.get("/hackathons/{hack_id}")
def api_hackathon_detail(hack_id: int, user: WebAuth = Depends(require_user)) -> dict:
    with session_scope() as s:
        h = s.query(Hackathon).get(hack_id)
        if h is None:
            raise HTTPException(status_code=404, detail="Hackathon not found.")
        data = serialize_hackathon(h, user, s)
        data["teammates"] = [
            {
                "person_id": t.person.id,
                "name": t.person.name,
                "contact": t.person.contact,
                "role": t.role,
            }
            for t in h.teammates
        ]
        data["announcements"] = [
            {
                "kind": a.kind,
                "title": a.title,
                "body": a.body,
                "url": a.url,
                "published_at": _dt_iso(a.published_at),
            }
            for a in h.announcements
        ]
    return data


# ---------------------------------------------------------------------------
# teammates / people
# ---------------------------------------------------------------------------
class TeammateIn(BaseModel):
    name: str = Field(min_length=1, max_length=500)
    contact: Optional[str] = None
    role: Optional[str] = None
    person_id: Optional[int] = None  # attach an existing person instead of a name


@router.post("/hackathons/{hack_id}/teammates")
def api_add_teammate(hack_id: int, body: TeammateIn, user: WebAuth = Depends(require_user)) -> dict:
    with session_scope() as s:
        h = s.query(Hackathon).get(hack_id)
        if h is None:
            raise HTTPException(status_code=404, detail="Hackathon not found.")
        if body.person_id is not None:
            person = s.query(Person).get(body.person_id)
            if person is None:
                raise HTTPException(status_code=404, detail="Person not found.")
        else:
            person = get_or_create_person(s, body.name, contact=body.contact)
        link_teammate(s, hack_id, person, role=body.role)
        return {"person_id": person.id, "name": person.name, "contact": person.contact, "role": body.role}


@router.delete("/hackathons/{hack_id}/teammates/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def api_remove_teammate(hack_id: int, person_id: int, user: WebAuth = Depends(require_user)) -> None:
    with session_scope() as s:
        from ..core.models import HackathonTeammate

        row = (
            s.query(HackathonTeammate)
            .filter_by(hackathon_id=hack_id, person_id=person_id)
            .first()
        )
        if row is not None:
            s.delete(row)


@router.get("/people")
def api_people(q: str | None = None, user: WebAuth = Depends(require_user)) -> list[dict]:
    with session_scope() as s:
        query = s.query(Person)
        if q:
            query = query.filter(Person.name.ilike(f"%{q.strip()}%"))
        people = query.order_by(Person.name).limit(500).all()
        result = []
        for p in people:
            hack_ids = [t.hackathon_id for t in p.hackathon_links]
            result.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "contact": p.contact,
                    "hackathon_ids": hack_ids,
                    "hackathon_count": len(hack_ids),
                }
            )
    return result


@router.get("/people/{person_id}/hackathons")
def api_person_hackathons(person_id: int, user: WebAuth = Depends(require_user)) -> list[dict]:
    with session_scope() as s:
        person = s.query(Person).get(person_id)
        if person is None:
            raise HTTPException(status_code=404, detail="Person not found.")
        subs = {
            (sub.chat_id, sub.hackathon_id): sub
            for sub in s.query(Subscription).filter_by(chat_id=user.chat_id).all()
        }
        rows = []
        for t in person.hackathon_links:
            h = t.hackathon
            if h is None:
                continue
            rows.append(
                {
                    **serialize_hackathon(h, user, s, subs),
                    "role": t.role,
                }
            )
    return rows


# ---------------------------------------------------------------------------
# subscriptions (mirror the bot's handle_callback semantics)
# ---------------------------------------------------------------------------
class SubscribeIn(BaseModel):
    registered: bool = True  # True = "I registered", False = just track


@router.post("/hackathons/{hack_id}/subscribe")
def api_subscribe(hack_id: int, body: SubscribeIn, user: WebAuth = Depends(require_user)) -> dict:
    with session_scope() as s:
        h = s.query(Hackathon).get(hack_id)
        if h is None:
            raise HTTPException(status_code=404, detail="Hackathon not found.")
        sub = (
            s.query(Subscription)
            .filter_by(chat_id=user.chat_id, hackathon_id=hack_id)
            .first()
        )
        if sub is None:
            sub = Subscription(chat_id=user.chat_id, hackathon_id=hack_id, is_registered=body.registered)
            s.add(sub)
        else:
            sub.is_registered = body.registered
    return {"registered": body.registered, "tracked": True}


@router.delete("/hackathons/{hack_id}/subscribe", status_code=status.HTTP_204_NO_CONTENT)
def api_unsubscribe(hack_id: int, user: WebAuth = Depends(require_user)) -> None:
    with session_scope() as s:
        sub = (
            s.query(Subscription)
            .filter_by(chat_id=user.chat_id, hackathon_id=hack_id)
            .first()
        )
        if sub is not None:
            s.delete(sub)


# ---------------------------------------------------------------------------
# sessions: upload + sync
# ---------------------------------------------------------------------------
@router.post("/sessions/{source}", dependencies=[Depends(require_upload_authorization)])
async def api_upload_session(source: str, file: UploadFile) -> dict:
    from ..sources.registration import SESSIONS_DIR

    if not source.isalnum():
        raise HTTPException(status_code=400, detail="Unsafe source name.")
    # Guard a storage_state JSON: it's small (<1MB typically).
    if file.size and file.size > 2 * 1024 * 1024:  # type: ignore[attr-defined]
        raise HTTPException(status_code=413, detail="Session file too large.")
    content = await file.read()
    try:
        import json

        data = json.loads(content)
        if "cookies" not in data and not any("origins" in d for d in data if isinstance(d, dict)):
            raise ValueError("missing cookies")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid session JSON: {exc}") from exc

    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    dest = SESSIONS_DIR / f"{source}.json"
    dest.write_bytes(content)
    return {"source": source, "bytes": len(content)}


@router.post("/sessions/{source}/sync")
async def api_sync(source: str, user: WebAuth = Depends(require_user)) -> dict:
    from ..sources.registration import session_exists, sync_registrations

    if not session_exists(source):
        raise HTTPException(status_code=404, detail=f"No session saved for '{source}'.")
    try:
        report = await asyncio.to_thread(sync_registrations, source, user.chat_id)
    except Exception as exc:  # noqa: BLE001 - surface error to the UI
        # Keep the SyncReport shape (pages_visited included) so the UI renders
        # consistently on failure, not "undefined pages visited".
        return {"error": repr(exc), "matched": [], "unmatched": [], "pages_visited": 0}
    return {
        "source": report.source,
        "matched": [
            {"title": h.title, "url": h.url, "hackathon_id": h.matched_hackathon_id}
            for h in report.matched
        ],
        "unmatched": [{"title": h.title, "url": h.url} for h in report.unmatched],
        "pages_visited": report.pages_visited,
    }


@router.post("/scrape-team/{hack_id}")
async def api_scrape_team(hack_id: int, user: WebAuth = Depends(require_user)) -> dict:
    """Trigger W2's teammate extractor for a hackathon (headless, best-effort)."""
    from ..scraper.teammates import scrape_teammates

    with session_scope() as s:
        h = s.query(Hackathon).get(hack_id)
        if h is None:
            raise HTTPException(status_code=404, detail="Hackathon not found.")
        source = h.source
    hits = await asyncio.to_thread(scrape_teammates, source, hack_id)
    # add hits to the join table
    with session_scope() as s2:
        for name, role in hits:
            person = get_or_create_person(s2, name)
            link_teammate(s2, hack_id, person, role=role)
    return {"found": [{"name": name, "role": role} for name, role in hits]}


@router.post("/refresh")
async def api_refresh(user: WebAuth = Depends(require_user)) -> dict:
    """Manual discovery refresh (mirrors the 6-hour scheduler job)."""
    from ..scraper.jobs import scrape_all

    counts = await scrape_all()
    return {"counts": counts}