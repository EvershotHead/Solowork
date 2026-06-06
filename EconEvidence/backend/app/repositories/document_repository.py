"""Document repository – data access for Document, DocumentVersion, DocumentSection, DocumentChunk, and EntityMention."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.entity import EntityMention
from app.models.evidence import DocumentChunk, DocumentSection
from app.models.ingestion import DocumentVersion
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    """Repository for Document CRUD and document-related queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(Document, session)

    # ── Business-ID lookup ────────────────────────────────────────────────

    def get_by_document_id(self, document_id: str) -> Document | None:
        """Look up a document by its business identifier ``document_id``."""
        return self.get_by_business_id("document_id", document_id)

    # ── Filtered listing ──────────────────────────────────────────────────

    def list_documents(
        self,
        *,
        document_type: str | None = None,
        source_id: str | None = None,
        processing_status: str | None = None,
        access_policy: str | None = None,
        language: str | None = None,
        is_sample: bool | None = None,
        query: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Document], int]:
        """Return a filtered, paginated list of non-deleted documents and the total count."""
        base = select(Document).where(Document.is_deleted.is_(False))

        if document_type is not None:
            base = base.where(Document.document_type == document_type)
        if source_id is not None:
            base = base.where(Document.source_id == source_id)
        if processing_status is not None:
            base = base.where(Document.processing_status == processing_status)
        if access_policy is not None:
            base = base.where(Document.access_policy == access_policy)
        if language is not None:
            base = base.where(Document.language == language)
        if is_sample is not None:
            base = base.where(Document.is_sample.is_(is_sample))
        if query is not None:
            base = base.where(Document.canonical_title.ilike(f"%{query}%"))

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        data_stmt = base.offset(offset).limit(limit)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    # ── Hash lookups ──────────────────────────────────────────────────────

    def get_by_content_hash(self, content_hash: str) -> Document | None:
        """Find a document version by content hash (checks DocumentVersion)."""
        stmt = (
            select(Document)
            .join(DocumentVersion, Document.document_id == DocumentVersion.document_id)
            .where(DocumentVersion.content_hash == content_hash)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_file_hash(self, file_hash: str) -> DocumentVersion | None:
        """Find a document version by file hash."""
        stmt = select(DocumentVersion).where(DocumentVersion.file_hash == file_hash)
        return self.session.execute(stmt).scalar_one_or_none()

    # ── Soft delete ───────────────────────────────────────────────────────

    def soft_delete(self, document_id: str) -> bool:
        """Mark a document as deleted without removing it from the database."""
        stmt = select(Document).where(Document.document_id == document_id)
        doc = self.session.execute(stmt).scalar_one_or_none()
        if doc is None:
            return False
        doc.is_deleted = True
        self.session.flush()
        return True

    # ── Version helpers ───────────────────────────────────────────────────

    def get_versions(self, document_id: str) -> list[DocumentVersion]:
        """Return all versions for a given document, ordered by version number."""
        stmt = (
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number)
        )
        return list(self.session.execute(stmt).scalars().all())

    def create_version(self, **kwargs: Any) -> DocumentVersion:
        """Create a new DocumentVersion record."""
        instance = DocumentVersion(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update_current_version(self, document_id: str, version_id: str) -> None:
        """Set the current_version_id on a document."""
        stmt = select(Document).where(Document.document_id == document_id)
        doc = self.session.execute(stmt).scalar_one_or_none()
        if doc is not None:
            doc.current_version_id = version_id
            self.session.flush()

    # ── Section / Chunk helpers ───────────────────────────────────────────

    def get_sections(
        self, document_id: str, version_id: str | None = None
    ) -> list[DocumentSection]:
        """Return sections for a document, optionally filtered by version."""
        stmt = select(DocumentSection).where(DocumentSection.document_id == document_id)
        if version_id is not None:
            stmt = stmt.where(DocumentSection.version_id == version_id)
        stmt = stmt.order_by(DocumentSection.order_index)
        return list(self.session.execute(stmt).scalars().all())

    def get_chunks(
        self, document_id: str, version_id: str | None = None
    ) -> list[DocumentChunk]:
        """Return chunks for a document, optionally filtered by version."""
        stmt = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        if version_id is not None:
            stmt = stmt.where(DocumentChunk.version_id == version_id)
        stmt = stmt.order_by(DocumentChunk.chunk_index)
        return list(self.session.execute(stmt).scalars().all())

    # ── Entity mention helpers ────────────────────────────────────────────

    def get_entities(self, document_id: str) -> list[EntityMention]:
        """Return all entity mentions linked to a document."""
        stmt = select(EntityMention).where(EntityMention.document_id == document_id)
        return list(self.session.execute(stmt).scalars().all())
