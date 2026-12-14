"""
Configuration management for Diários da República MCP server.

Uses Pydantic Settings for environment variable parsing with validation.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server identity
    server_name: str = "diarios-republica-mcp"
    server_version: str = "0.1.0"

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/dre.db",
        description="SQLAlchemy async database URL",
    )

    # DRE.pt sync settings
    dre_base_url: str = "https://dre.pt"
    dre_rss_url: str = "https://dre.pt/rss/dre_legislacao_consolidada.xml"
    dre_rate_limit_rps: float = Field(
        default=1.0,
        description="Maximum requests per second to dre.pt",
        ge=0.1,
        le=10.0,
    )
    dre_request_timeout: float = Field(
        default=30.0,
        description="HTTP request timeout in seconds",
        ge=5.0,
        le=300.0,
    )
    dre_max_retries: int = Field(
        default=3,
        description="Maximum retry attempts for failed requests",
        ge=0,
        le=10,
    )

    # PDF processing
    pdf_max_pages: int = Field(
        default=500,
        description="Maximum pages to process per PDF (safety limit)",
        ge=1,
        le=5000,
    )
    pdf_extract_timeout: float = Field(
        default=60.0,
        description="PDF extraction timeout in seconds",
        ge=5.0,
        le=600.0,
    )

    # Sync scheduling
    sync_interval_hours: int = Field(
        default=24,
        description="Hours between automatic sync runs",
        ge=1,
        le=168,
    )
    sync_backfill_start_year: int = Field(
        default=2000,
        description="Year to start historical backfill",
        ge=1976,
        le=2026,
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Logging level",
        pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
    )

    # Data directory
    data_dir: Path = Field(
        default=Path("./data"),
        description="Directory for database and cache files",
    )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        # Ensure data directory exists
        self.data_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
