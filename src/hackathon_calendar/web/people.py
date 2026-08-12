"""Person / teammate helpers shared by the web API and sync flows."""
from __future__ import annotations

import re

from ..core.models import HackathonTeammate, Person


def norm_name(name: str) -> str:
    """Normalized dedupe key for a person's name (letters + digits, lowercased)."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def get_or_create_person(session, name: str, contact: str | None = None) -> Person:
    """Fetch the Person for `name`, creating on first sight (dedupes on norm key)."""
    cleaned = " ".join(name.split()).strip()
    if not cleaned:
        raise ValueError("name must not be blank")
    norm = norm_name(cleaned)
    person = session.query(Person).filter_by(name_norm=norm).first()
    if person is None:
        person = Person(name=cleaned, name_norm=norm, contact=contact)
        session.add(person)
    elif contact and not person.contact:
        person.contact = contact
    return person


def link_teammate(session, hackathon_id: int, person, role: str | None = None) -> HackathonTeammate:
    """Attach a person to a hackathon unless it's already linked; returns the row."""
    existing = (
        session.query(HackathonTeammate)
        .filter_by(hackathon_id=hackathon_id, person_id=person.id)
        .first()
    )
    if existing is None:
        existing = HackathonTeammate(hackathon_id=hackathon_id, person_id=person.id, role=role)
        session.add(existing)
    return existing