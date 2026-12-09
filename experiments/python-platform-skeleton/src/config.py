"""Configuration for every process type.

All settings come from environment variables (prefix ``CMMS_``) or an optional
``.env`` file.  Secrets are never defaulted in code (CON-040).
"""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration."""

    model_config = SettingsConfigDict(
        env_prefix="CMMS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["dev", "test", "staging", "prod"] = "dev"
    app_name: str = "Agentic CMMS"
    api_prefix: str = "/api/v1"
    docs_enabled: bool = True

    # --- storage -----------------------------------------------------------
    database_url: str = "sqlite+pysqlite:///./cmms.db"
    database_echo: bool = False
    database_pool_size: int = 10
    database_max_overflow: int = 20
    auto_create_schema: bool = True

    # --- security ----------------------------------------------------------
    jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    step_up_minutes: int = 10
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    rate_limit_per_minute: int = 600
    auth_rate_limit_per_minute: int = 30
    enforce_idempotency_key: bool = True
    require_https: bool = False

    # --- platform ----------------------------------------------------------
    default_locale: str = "en"
    supported_locales: list[str] = Field(default_factory=lambda: ["en", "zh-Hans", "ar"])
    default_timezone: str = "UTC"
    file_storage_root: Path = Path("./var/files")
    max_upload_mb: int = 25
    job_poll_seconds: float = 2.0
    job_batch_size: int = 20
    outbox_batch_size: int = 100

    # --- OT (read-only) ----------------------------------------------------
    mqtt_enabled: bool = False
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_client_id: str = "cmms-ingestor"
    mqtt_topic_filter: str = "spBv1.0/#"
    mqtt_tls: bool = False
    ingest_api_key: str | None = None

    # --- agents ------------------------------------------------------------
    agents_enabled: bool = True
    agent_kill_switch: bool = False
    model_provider: Literal["offline", "openai_compatible"] = "offline"
    model_base_url: str | None = None
    model_api_key: str | None = None
    model_name: str = "gpt-4o-mini"
    model_timeout_seconds: float = 30.0
    model_max_tokens: int = 2048
    agent_run_token_budget: int = 60_000
    agent_run_tool_budget: int = 12
    agent_run_wall_seconds: float = 60.0
    agent_default_autonomy: Literal["L0", "L1", "L2"] = "L1"

    # --- observability -----------------------------------------------------
    otel_enabled: bool = False
    otel_service_name: str = "agentic-cmms"
    otel_exporter_otlp_endpoint: str | None = None
    log_level: str = "INFO"
    log_format: Literal["json", "console"] = "json"

    # --- web ---------------------------------------------------------------
    web_dist: Path = Path("web/dist")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgres")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()


def reset_settings_cache() -> None:
    """Clear the settings cache (tests only)."""
    get_settings.cache_clear()
