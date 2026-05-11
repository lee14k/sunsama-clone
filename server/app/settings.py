from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5434/sunsama")
    google_client_id: str = ""
    google_client_secret: str = ""
    allowed_email: str = ""
    session_secret: str = "dev-secret-change-me"
    app_url: str = "http://localhost:5173"
    timezone: str = "America/New_York"

    session_cookie_name: str = "sunsama_session"
    session_lifetime_days: int = 30
    secure_cookies: bool = False  # True in production


@lru_cache
def get_settings() -> Settings:
    return Settings()
