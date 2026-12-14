"""Centralized application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings. Values come from the environment or the .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Personal Expense Tracker"
    app_version: str = "1.0.0"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_v1_prefix: str = "/api/v1"
    enable_docs: bool = True

    database_url: str = "sqlite:///./expense_tracker.db"

    # No default on purpose: the app must not start without a real secret.
    secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, gt=0)

    cors_origins: str = "http://localhost:8501"

    @model_validator(mode="after")
    def _check_production_safety(self) -> "Settings":
        """Refuse obviously unsafe production configuration."""
        if self.environment == "production":
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.secret_key.startswith("change-me"):
                raise ValueError("SECRET_KEY must be changed in production")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        """True when the configured database is SQLite."""
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings instance (created once per process)."""
    return Settings()  # type: ignore[call-arg]
