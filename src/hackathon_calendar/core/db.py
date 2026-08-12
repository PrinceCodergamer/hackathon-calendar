"""Database engine, session factory and init helpers."""
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import get_settings
from .models import Base


def engine():
    settings = get_settings()
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db_url = f"sqlite:///{settings.database_path}"
    return create_engine(db_url, connect_args={"check_same_thread": False})


# Lazily created so config is available at call time.
_engine = None
_SessionLocal = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = engine()
    return _engine


def session_factory():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=_get_engine(), expire_on_commit=False)
    return _SessionLocal


def init_db() -> None:
    """Create all tables (idempotent)."""
    Base.metadata.create_all(_get_engine())


@contextmanager
def session_scope():
    """Context manager yielding a session, committing on success / rolling back on error."""
    session = session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()