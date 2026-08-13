"""Application configuration, loaded from environment variables.

Uses pydantic-settings so every config value is validated and typed at
startup rather than failing deep inside a request handler. No secrets are
hardcoded anywhere in this module -- `Settings()` reads from the process
environment / a `.env` file (see `.env.example` at the repo root), and
`.env` is gitignored.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_name: str = "CareerMatch AI API"
    environment: str = Field(default="development")  # development | staging | production
    debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")

    # --- CORS ---
    cors_allow_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # --- Database ---
    # Example: postgresql+psycopg2://user:password@localhost:5432/careermatch
    database_url: str = Field(
        default="postgresql+psycopg2://careermatch:careermatch@localhost:5432/careermatch"
    )
    db_pool_size: int = Field(default=5)
    db_echo: bool = Field(default=False)

    # --- File uploads ---
    max_resume_upload_mb: int = Field(default=5)
    allowed_resume_content_types: list[str] = Field(default_factory=lambda: ["application/pdf"])

    # --- ML artifacts ---
    ml_artifacts_dir: Path = Field(default=REPO_ROOT / "ml" / "artifacts")

    @property
    def max_resume_upload_bytes(self) -> int:
        return self.max_resume_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton -- env is read once per process."""
    return Settings()
