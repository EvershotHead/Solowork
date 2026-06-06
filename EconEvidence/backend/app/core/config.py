"""Application configuration using Pydantic Settings."""

from __future__ import annotations

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central application settings.

    Values are loaded from environment variables or a ``.env`` file.
    """

    # ── Application ──────────────────────────────────────────────────────
    APP_NAME: str = "EconEvidence"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # ── Database ─────────────────────────────────────────────────────────
    POSTGRES_DB: str = "econevidence"
    POSTGRES_USER: str = "econevidence"
    POSTGRES_PASSWORD: str = "change_me"
    DATABASE_URL: str = (
        "postgresql+psycopg://econevidence:change_me@localhost:5432/econevidence"
    )

    # ── Storage ──────────────────────────────────────────────────────────
    STORAGE_ROOT: str = "/app/storage"
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_UPLOAD_EXTENSIONS: list[str] = [
        ".pdf", ".md", ".txt", ".html", ".htm", ".csv",
    ]

    @field_validator("ALLOWED_UPLOAD_EXTENSIONS", mode="before")
    @classmethod
    def _parse_extensions(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [ext.strip() for ext in v.split(",") if ext.strip()]
        return v

    # ── Frontend / CORS ──────────────────────────────────────────────────
    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]

    @field_validator("CORS_ALLOWED_ORIGINS", mode="before")
    @classmethod
    def _parse_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # ── Semantic search ──────────────────────────────────────────────────
    SEMANTIC_SEARCH_PROVIDER: str = "tfidf"
    SENTENCE_TRANSFORMER_MODEL: str = ""

    # ── URL import ───────────────────────────────────────────────────────
    URL_IMPORT_TIMEOUT_SECONDS: int = 20
    URL_IMPORT_MAX_SIZE_MB: int = 20
    URL_IMPORT_USER_AGENT: str = "EconEvidence/0.1 Research Document Importer"

    # ── Policy Intelligence ─────────────────────────────────────────────
    POLICY_SYNC_ENABLED: bool = True
    POLICY_SYNC_DEFAULT_RATE_LIMIT_PER_MINUTE: int = 20
    POLICY_SYNC_DEFAULT_CONCURRENCY: int = 2
    POLICY_FETCH_TIMEOUT_SECONDS: int = 20
    POLICY_FETCH_MAX_REDIRECTS: int = 5
    POLICY_FETCH_MAX_HTML_SIZE_MB: int = 20
    POLICY_ATTACHMENT_MAX_SIZE_MB: int = 100
    POLICY_MAX_DISCOVERY_PAGES: int = 10
    POLICY_MAX_ITEMS_PER_SYNC: int = 500
    POLICY_RESPECT_ROBOTS: bool = True
    POLICY_USER_AGENT: str = "EconEvidence/0.2 Policy Research Importer"
    POLICY_CLASSIFICATION_MODE: str = "rule_based"
    POLICY_INTENSITY_SCORE_VERSION: str = "v1"

    # ── Logging ──────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


def get_settings() -> Settings:
    """Return a cached ``Settings`` instance."""
    return Settings()
