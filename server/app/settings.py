import os
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)

    database_url: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5434/sunsama")
    google_client_id: str = ""
    google_client_secret: str = ""
    allowed_email: str = ""
    session_secret: str = "dev-secret-change-me"
    app_url: str = "http://localhost:5173"
    timezone: str = "America/New_York"

    session_cookie_name: str = "sunsama_session"
    session_lifetime_days: int = 30
    secure_cookies: bool = False  # True in production (forced on Railway)

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        """Rewrite plain postgres URLs to the asyncpg driver.

        Railway (and other Heroku-style platforms) inject DATABASE_URL as
        ``postgresql://`` (or legacy ``postgres://``). SQLAlchemy resolves those
        schemes to psycopg2, which is not installed here — the app is async-only.
        Normalizing at the settings layer covers both the app engine (app/db.py)
        and alembic migrations (alembic/env.py), which both read this field.
        Explicit drivers (e.g. ``postgresql+asyncpg://``) are left untouched.
        """
        if value.startswith("postgres://"):
            return "postgresql+asyncpg://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            return "postgresql+asyncpg://" + value.removeprefix("postgresql://")
        return value

    @model_validator(mode="after")
    def _enforce_production_config(self) -> "Settings":
        """Fail fast on Railway when the service is misconfigured.

        Local dev (no RAILWAY_ENVIRONMENT) is unaffected.
        """
        if not os.environ.get("RAILWAY_ENVIRONMENT"):
            return self

        if self.session_secret == "dev-secret-change-me" or len(self.session_secret) < 32:
            raise ValueError(
                "SESSION_SECRET must be a random secret of at least 32 characters in "
                "production (generate one with: openssl rand -hex 32)"
            )
        if not self.allowed_email:
            raise ValueError(
                "ALLOWED_EMAIL must be set in production: this is a single-user app and "
                "sign-in must be allowlisted to your email"
            )
        if self.app_url.startswith("http://localhost"):
            raise ValueError(
                "APP_URL still points at localhost; set it to your deployed URL "
                "(e.g. https://<app>.up.railway.app) or post-login redirects will dead-end"
            )
        if "localhost" in self.database_url:
            raise ValueError(
                "DATABASE_URL points at localhost; reference the Railway Postgres "
                "plugin's DATABASE_URL variable on this service"
            )
        self.secure_cookies = True
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
