"""Evidence models – DocumentSection, DocumentChunk, and EvidenceSpan."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UUID


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DocumentSection(Base):
    __tablename__ = "document_sections"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    section_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    document_id: Mapped[str] = mapped_column(
        String, ForeignKey("documents.document_id"), index=True
    )
    version_id: Mapped[str] = mapped_column(
        String, ForeignKey("document_versions.version_id"), index=True
    )
    parent_section_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_sections.section_id"), nullable=True, index=True
    )
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    section_type: Mapped[str] = mapped_column(String, default="unknown")
    level: Mapped[int] = mapped_column(Integer, default=0)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # ── Relationships ────────────────────────────────────────────────────
    document: Mapped["Document"] = relationship(back_populates="sections")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chunk_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    document_id: Mapped[str] = mapped_column(
        String, ForeignKey("documents.document_id"), index=True
    )
    version_id: Mapped[str] = mapped_column(
        String, ForeignKey("document_versions.version_id"), index=True
    )
    section_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_sections.section_id"), nullable=True, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer)
    text_content: Mapped[str] = mapped_column(Text)
    token_estimate: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    # Placeholder for full-text search vector; replace with TSVECTOR + GIN index when ready.
    search_vector: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class EvidenceSpan(Base):
    __tablename__ = "evidence_spans"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evidence_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    document_id: Mapped[str] = mapped_column(
        String, ForeignKey("documents.document_id"), index=True
    )
    version_id: Mapped[str] = mapped_column(
        String, ForeignKey("document_versions.version_id"), index=True
    )
    section_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_sections.section_id"), nullable=True, index=True
    )
    chunk_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_chunks.chunk_id"), nullable=True, index=True
    )
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quoted_text: Mapped[str] = mapped_column(Text)
    context_before: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_after: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_type: Mapped[str] = mapped_column(String, default="other")
    extraction_method: Mapped[str] = mapped_column(String, default="parser")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
