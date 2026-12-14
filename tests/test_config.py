"""
Tests for configuration management.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from diarios_republica_mcp.config import Settings, get_settings


class TestSettingsDefaults:
    """Test default configuration values."""

    def test_server_name_default(self) -> None:
        settings = Settings()
        assert settings.server_name == "diarios-republica-mcp"

    def test_server_version_default(self) -> None:
        settings = Settings()
        assert settings.server_version == "0.1.0"

    def test_database_url_default(self) -> None:
        settings = Settings()
        assert "sqlite+aiosqlite" in settings.database_url

    def test_dre_base_url_default(self) -> None:
        settings = Settings()
        assert settings.dre_base_url == "https://dre.pt"

    def test_dre_rate_limit_default(self) -> None:
        settings = Settings()
        assert settings.dre_rate_limit_rps == 1.0

    def test_log_level_default(self) -> None:
        settings = Settings()
        assert settings.log_level == "INFO"


class TestSettingsValidation:
    """Test configuration validation."""

    def test_dre_rate_limit_ge_0_1(self) -> None:
        with pytest.raises(ValidationError):
            Settings(dre_rate_limit_rps=0.05)

    def test_dre_rate_limit_le_10(self) -> None:
        with pytest.raises(ValidationError):
            Settings(dre_rate_limit_rps=15.0)

    def test_log_level_valid_values(self) -> None:
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            settings = Settings(log_level=level)
            assert settings.log_level == level

    def test_log_level_invalid_rejected(self) -> None:
        with pytest.raises(ValidationError):
            Settings(log_level="INVALID")

    def test_sync_interval_hours_bounds(self) -> None:
        with pytest.raises(ValidationError):
            Settings(sync_interval_hours=0)
        with pytest.raises(ValidationError):
            Settings(sync_interval_hours=200)

    def test_backfill_year_bounds(self) -> None:
        with pytest.raises(ValidationError):
            Settings(sync_backfill_start_year=1970)
        with pytest.raises(ValidationError):
            Settings(sync_backfill_start_year=2030)


class TestSettingsFromEnvironment:
    """Test loading settings from environment variables."""

    def test_env_override_server_name(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SERVER_NAME", "custom-name")
        settings = Settings()
        assert settings.server_name == "custom-name"

    def test_env_override_database_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/db")
        settings = Settings()
        assert "postgresql+asyncpg" in settings.database_url

    def test_env_override_rate_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        expected_rate = 2.5
        monkeypatch.setenv("DRE_RATE_LIMIT_RPS", str(expected_rate))
        settings = Settings()
        assert settings.dre_rate_limit_rps == expected_rate


class TestSettingsCaching:
    """Test settings singleton caching."""

    def test_get_settings_returns_same_instance(self) -> None:
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_get_settings_after_env_change(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # First call caches
        s1 = get_settings()
        # Change env (won't affect cached instance)
        monkeypatch.setenv("SERVER_NAME", "changed")
        s2 = get_settings()
        assert s1 is s2
        assert s1.server_name == "diarios-republica-mcp"  # Original value


class TestDataDirectoryCreation:
    """Test data directory is created."""

    def test_data_dir_created(self, tmp_path: Path) -> None:
        custom_dir = tmp_path / "custom_data"
        Settings(data_dir=custom_dir)
        assert custom_dir.exists()
        assert custom_dir.is_dir()
