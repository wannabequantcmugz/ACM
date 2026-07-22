"""
Typed application settings.

All configuration comes from environment variables or a .env file.
No hardcoded values outside this file.
Pydantic-settings validates and types every field at startup —
a missing required variable raises immediately, not at first use.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"
    app_name: str = "ACM Observatory"

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://acm:acm@localhost:5432/acm",
        description="Async SQLAlchemy connection string",
    )
    database_echo: bool = False
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Auth0
    auth0_domain: str = ""
    auth0_audience: str = ""
    auth0_algorithms: list[str] = ["RS256"]

    # Observatory — single user ID for V1
    # In V2 this is replaced by JWT sub claim
    default_owner_id: str = "00000000-0000-0000-0000-000000000001"

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION

    @property
    def is_test(self) -> bool:
        return self.environment == Environment.TEST


def get_settings() -> Settings:
    """
    Returns a Settings instance.
    In production, called once and cached.
    In tests, called fresh per test to allow overrides.
    """
    return Settings()
