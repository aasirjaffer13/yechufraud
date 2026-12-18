"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Runtime configuration for the YechuFraud API."""

    app_name: str = "YechuFraud API"
    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"

    # SQLite is a local fallback. PostgreSQL is configured through DATABASE_URL.
    database_url: str = "sqlite:///./yechufraud.db"

    # Artifacts live in <model_artifact_dir>/v<model_version>/.
    model_artifact_dir: str = "models"
    model_version: str = "1.0.0"

    # Optional overrides. Defaults come from the versioned model metadata.
    prediction_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    risk_medium_threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    risk_high_threshold: float | None = Field(default=None, ge=0.0, le=1.0)

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse the comma-separated CORS origin setting."""

        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def artifact_path(self) -> Path:
        """Return the resolved versioned artifact directory."""

        base = Path(self.model_artifact_dir)
        if not base.is_absolute():
            base = PROJECT_ROOT / base
        version_directory = self.model_version
        if not version_directory.startswith("v"):
            version_directory = f"v{version_directory}"
        return base / version_directory

    @model_validator(mode="after")
    def validate_risk_overrides(self) -> "Settings":
        """Validate optional risk-boundary overrides."""

        if (
            self.risk_medium_threshold is not None
            and self.risk_high_threshold is not None
            and self.risk_medium_threshold >= self.risk_high_threshold
        ):
            raise ValueError("RISK_MEDIUM_THRESHOLD must be lower than RISK_HIGH_THRESHOLD.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()