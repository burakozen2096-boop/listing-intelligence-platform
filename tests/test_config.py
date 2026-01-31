"""Unit tests for configuration module."""

import pytest

from cmi.config import Settings, get_settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self):
        """Settings should have sensible defaults."""
        settings = Settings()
        assert settings.postgres_user == "cmi"
        assert settings.postgres_db == "cmi"
        assert settings.postgres_host == "127.0.0.1"
        assert settings.postgres_port == 5433
        assert settings.log_level == "INFO"

    def test_database_url_construction(self):
        """database_url property should construct valid URL."""
        settings = Settings()
        url = settings.database_url
        assert url.startswith("postgresql://")
        assert "cmi" in url
        assert "127.0.0.1" in url

    def test_get_settings_returns_instance(self):
        """get_settings should return a Settings instance."""
        settings = get_settings()
        assert isinstance(settings, Settings)

    def test_project_root_exists(self):
        """project_root should point to valid directory."""
        settings = get_settings()
        assert settings.project_root.exists()

    def test_migrations_dir_path(self):
        """migrations_dir should point to migrations folder."""
        settings = get_settings()
        assert "migrations" in str(settings.migrations_dir)
