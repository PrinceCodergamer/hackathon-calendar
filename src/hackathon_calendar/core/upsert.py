"""Idempotent persistence of normalized hackathon records (shared by adapters & scripts)."""
from .models import Hackathon


def upsert_hackathon(session, source: str, source_id: str, **fields) -> Hackathon:
    """Fetch-or-create a hackathon by (source, source_id) and update provided fields."""
    row = session.query(Hackathon).filter_by(source=source, source_id=source_id).first()
    if row is None:
        row = Hackathon(source=source, source_id=source_id)
        session.add(row)
    for key, value in fields.items():
        if value is not None:
            setattr(row, key, value)
    session.flush()  # ensure row.id is available to callers right away
    return row