"""FastAPI dependency injection providers."""

from __future__ import annotations

from functools import lru_cache
from typing import Generator

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import get_db as _get_db


# ── Settings ──────────────────────────────────────────────────────────────

@lru_cache
def get_settings() -> Settings:
    """Return a cached ``Settings`` singleton."""
    return Settings()


# ── Database ──────────────────────────────────────────────────────────────

def get_db() -> Generator[Session, None, None]:
    """Yield a database session (delegated to core.database)."""
    yield from _get_db()


# ── Repositories & services (lazy imports to avoid circular deps) ─────────

def get_storage_service():
    """Return a :class:`StorageService` instance."""
    from app.services.sources.storage_service import StorageService

    return StorageService()


def get_source_repository():
    """Return a :class:`SourceRepository` instance."""
    from app.repositories.source_repository import SourceRepository

    return SourceRepository()


def get_document_repository():
    """Return a :class:`DocumentRepository` instance."""
    from app.repositories.document_repository import DocumentRepository

    return DocumentRepository()


def get_ingestion_repository():
    """Return a :class:`IngestionRepository` instance."""
    from app.repositories.ingestion_repository import IngestionRepository

    return IngestionRepository()


def get_evidence_repository():
    """Return a :class:`EvidenceRepository` instance."""
    from app.repositories.evidence_repository import EvidenceRepository

    return EvidenceRepository()


def get_entity_repository():
    """Return a :class:`EntityRepository` instance."""
    from app.repositories.entity_repository import EntityRepository

    return EntityRepository()
