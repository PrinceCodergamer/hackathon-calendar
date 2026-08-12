"""App configuration, loaded from .env or environment variables."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    telegram_bot_token: str = ""
    allowed_chat_ids: list[int] = []

    # Storage / time
    database_path: str = "data/hackathon_calendar.db"
    sessions_dir: str = "data/sessions"  # captured platform sessions (git-ignored)
    timezone: str = "Asia/Kolkata"

    # Source toggles
    src_devpost: bool = True
    src_devfolio: bool = True
    src_unstop: bool = True
    src_commudle: bool = True

    # Web dashboard / Clerk auth
    web_host: str = "0.0.0.0"
    web_port: int = 8000
    clerk_publishable_key: str = ""  # pk_… — identifies the Clerk app (frontend uses it)
    clerk_issuer: str = ""  # https://<subdomain>.clerk.accounts — JWT issuer for verification
    web_allowed_emails: list[str] = []  # defense-in-depth: only these emails may use the API
    upload_token: str = ""  # optional shared secret for PC→cloud session upload (minus Clerk flow)
    web_new_window_days: int = 7  # how far back "new" hackathons reach

    # Scheduler
    discovery_interval_minutes: int = 360
    deadline_check_hour: int = 9
    deadline_check_minute: int = 5
    reminder_lookahead_days: list[int] = [7, 3, 1, 0]

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"

    @field_validator("allowed_chat_ids", "reminder_lookahead_days", mode="before")
    @classmethod
    def _split_int_list(cls, v):
        """Accept both JSON arrays and comma-separated env strings."""
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v

    @field_validator("web_allowed_emails", mode="before")
    @classmethod
    def _split_str_list(cls, v):
        """Accept both JSON arrays and comma-separated env strings."""
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()