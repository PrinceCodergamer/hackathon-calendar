"""Base types & interface shared by every hackathon source adapter."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ScrapedHackathon:
    """Normalized, source-agnostic hackathon record returned by adapters."""

    source_id: str
    title: str
    url: str
    registration_deadline: datetime | None = None
    submission_deadline: datetime | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    prizes: dict | None = None
    location: str | None = None
    mode: str | None = None  # online | offline | hybrid
    problem_statement_url: str | None = None
    extra: dict = field(default_factory=dict)


class BaseAdapter(ABC):
    """One platform. `name` doubles as the registry key and `SRC_<name>` config toggle."""

    name: str = "base"

    @abstractmethod
    async def fetch(self) -> list[ScrapedHackathon]:
        """Fetch all live/upcoming hackathons from this source."""
        raise NotImplementedError