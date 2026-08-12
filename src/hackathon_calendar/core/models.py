"""SQLAlchemy ORM models for the hackathon calendar."""
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .util.time import now_utc


class Base(DeclarativeBase):
    pass


class Hackathon(Base):
    """A single hackathon as discovered from a source platform."""

    __tablename__ = "hackathons"
    __table_args__ = (UniqueConstraint("source", "source_id", name="uq_hackathon_source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    source_id: Mapped[str] = mapped_column(String(255))  # platform slug / external id
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1000))

    registration_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    submission_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    prizes: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    mode: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # online | offline | hybrid
    problem_statement_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)

    announcements: Mapped[list["Announcement"]] = relationship(
        back_populates="hackathon", cascade="all, delete-orphan"
    )
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="hackathon", cascade="all, delete-orphan"
    )
    teammates: Mapped[list["HackathonTeammate"]] = relationship(
        back_populates="hackathon", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Hackathon {self.source}/{self.source_id} {self.title!r}>"


class Announcement(Base):
    """A tracked change on a hackathon page (new problem statement, news, deadline update)."""

    __tablename__ = "announcements"
    __table_args__ = (UniqueConstraint("hackathon_id", "kind", "body", name="uq_announcement"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(ForeignKey("hackathons.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))  # problem_statement | news | deadline_change
    title: Mapped[str] = mapped_column(String(500), default="")
    body: Mapped[str] = mapped_column(Text)
    url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    noticed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)  # when we alerted user

    hackathon: Mapped[Hackathon] = relationship(back_populates="announcements")


class Subscription(Base):
    """A user (chat) following a hackathon, optionally marked as registered."""

    __tablename__ = "subscriptions"
    __table_args__ = (UniqueConstraint("chat_id", "hackathon_id", name="uq_subscription"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    chat_id: Mapped[int] = mapped_column(Integer, index=True)
    hackathon_id: Mapped[int] = mapped_column(ForeignKey("hackathons.id"), index=True)
    is_registered: Mapped[bool] = mapped_column(Boolean, default=False)  # manual "I registered"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

    hackathon: Mapped[Hackathon] = relationship(back_populates="subscriptions")

    def __repr__(self) -> str:
        return f"<Subscription chat={self.chat_id} hackathon={self.hackathon_id} reg={self.is_registered}>"


class ScrapeRun(Base):
    """Observability of connectivity per source."""

    __tablename__ = "scrape_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="running")  # running | ok | error
    count: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ReminderLog(Base):
    """Dedupe guard: records which (subscription, deadline-kind, lookahead, target date)
    has already been announced, so a restart or duplicate cron never double-sends."""

    __tablename__ = "reminder_log"
    __table_args__ = (
        UniqueConstraint(
            "subscription_id", "kind", "lookahead_days", "target_date",
            name="uq_reminder_sent",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id"), index=True)
    chat_id: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(32))  # registration | submission | announcement
    lookahead_days: Mapped[int] = mapped_column(Integer, default=0)
    target_date: Mapped[datetime] = mapped_column(Date)  # the deadline whose day we announced
    notified_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class ChatPref(Base):
    """Per-chat UI preference (Settings tab → reminder lead-time override).

    `reminder_lookahead_days` is a comma-separated int list ("" / NULL = fall back
    to REMINDER_LOOKAHEAD_DAYS from config), stored as text since SQLite has no
    native array column.
    """

    __tablename__ = "chat_prefs"

    chat_id: Mapped[int] = mapped_column(primary_key=True)
    reminder_lookahead_days: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class Person(Base):
    """A person on the user's team (shared across hackathons — 'people' list).

    Deduplicated on a normalized lowercase name so the same teammate reattached
    across hackathons stays one row, letting us answer 'which hackathons is X on?'.
    """

    __tablename__ = "persons"
    __table_args__ = (UniqueConstraint("name_norm", name="uq_person_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(500))
    name_norm: Mapped[str] = mapped_column(String(500))  # regex-lowered, dedupe key
    contact: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # @handle/phone/email
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

    hackathon_links: Mapped[list["HackathonTeammate"]] = relationship(
        back_populates="person", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Person {self.name!r}>"


class HackathonTeammate(Base):
    """Join: a Person is a teammate on a specific Hackathon (unique per pair)."""

    __tablename__ = "hackathon_teammates"
    __table_args__ = (
        UniqueConstraint("hackathon_id", "person_id", name="uq_hackathon_teammate"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(ForeignKey("hackathons.id"), index=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("persons.id"), index=True)
    role: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)  # e.g. "backend", "design"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)

    hackathon: Mapped[Hackathon] = relationship(back_populates="teammates")
    person: Mapped[Person] = relationship(back_populates="hackathon_links")

    def __repr__(self) -> str:
        return f"<HackathonTeammate hack={self.hackathon_id} person={self.person_id}>"