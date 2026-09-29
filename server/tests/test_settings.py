"""Settings hardening: DB URL normalization and Railway fail-fast validation.

Settings is constructed directly with explicit kwargs and _env_file=None so a
developer's local server/.env can never leak into these tests.
"""

import pytest

from app.settings import Settings

PROD_KWARGS = dict(
    database_url="postgresql://user:pw@postgres.railway.internal:5432/railway",
    session_secret="0123456789abcdef0123456789abcdef",
    allowed_email="kailee.hamre@gmail.com",
    app_url="https://sunsama-clone.up.railway.app",
)


def make_settings(**overrides) -> Settings:
    kwargs = {**PROD_KWARGS, **overrides}
    return Settings(_env_file=None, **kwargs)


class TestDatabaseUrlNormalization:
    def test_postgres_scheme_rewritten(self):
        s = make_settings(database_url="postgres://u:p@host:5432/db")
        assert s.database_url == "postgresql+asyncpg://u:p@host:5432/db"

    def test_postgresql_scheme_rewritten(self):
        # Exactly what Railway injects.
        s = make_settings(database_url="postgresql://u:p@host:5432/db")
        assert s.database_url == "postgresql+asyncpg://u:p@host:5432/db"

    def test_asyncpg_url_unchanged(self):
        url = "postgresql+asyncpg://u:p@host:5432/db"
        assert make_settings(database_url=url).database_url == url

    def test_other_explicit_driver_unchanged(self):
        url = "postgresql+psycopg://u:p@host:5432/db"
        assert make_settings(database_url=url).database_url == url


class TestProductionValidator:
    @pytest.fixture(autouse=True)
    def _on_railway(self, monkeypatch):
        monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")

    def test_valid_prod_config_passes_and_forces_secure_cookies(self):
        s = make_settings(secure_cookies=False)
        assert s.secure_cookies is True

    def test_default_session_secret_rejected(self):
        with pytest.raises(ValueError, match="SESSION_SECRET"):
            make_settings(session_secret="dev-secret-change-me")

    def test_short_session_secret_rejected(self):
        with pytest.raises(ValueError, match="SESSION_SECRET"):
            make_settings(session_secret="too-short")

    def test_empty_allowed_email_rejected(self):
        with pytest.raises(ValueError, match="ALLOWED_EMAIL"):
            make_settings(allowed_email="")

    def test_localhost_app_url_rejected(self):
        with pytest.raises(ValueError, match="APP_URL"):
            make_settings(app_url="http://localhost:5173")

    def test_localhost_database_url_rejected(self):
        with pytest.raises(ValueError, match="DATABASE_URL"):
            make_settings(database_url="postgresql+asyncpg://postgres:postgres@localhost:5434/sunsama")


class TestLocalDevUnaffected:
    @pytest.fixture(autouse=True)
    def _not_on_railway(self, monkeypatch):
        monkeypatch.delenv("RAILWAY_ENVIRONMENT", raising=False)

    def test_dev_defaults_construct_fine(self):
        s = Settings(_env_file=None)
        assert s.session_secret == "dev-secret-change-me"
        assert s.secure_cookies is False
        assert "localhost:5434" in s.database_url

    def test_normalization_still_applies_locally(self):
        s = Settings(_env_file=None, database_url="postgresql://postgres:postgres@localhost:5434/sunsama")
        assert s.database_url.startswith("postgresql+asyncpg://")

    def test_empty_env_value_falls_back_to_default(self, tmp_path):
        # env.sample ships `SESSION_SECRET=` (present but empty); env_ignore_empty
        # must make that behave like "unset" so the documented dev fallback applies.
        env_file = tmp_path / ".env"
        env_file.write_text("SESSION_SECRET=\nALLOWED_EMAIL=\n")
        s = Settings(_env_file=env_file)
        assert s.session_secret == "dev-secret-change-me"
        assert s.allowed_email == ""
