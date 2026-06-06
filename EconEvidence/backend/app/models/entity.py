"""Entity models – Entity and EntityMention."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUID


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Entity(Base):
    __tablename__ = "entities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entity_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    canonical_name: Mapped[str] = mapped_column(String, index=True)
    entity_type: Mapped[str] = mapped_column(String, index=True)
    language: Mapped[str] = mapped_column(String, default="zh")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    external_ids_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    aliases_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    normalized_name: Mapped[str] = mapped_column(String, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class EntityMention(Base):
    __tablename__ = "entity_mentions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    mention_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    entity_id: Mapped[str] = mapped_column(
        String, ForeignKey("entities.entity_id"), index=True
    )
    document_id: Mapped[str] = mapped_column(
        String, ForeignKey("documents.document_id"), index=True
    )
    version_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_versions.version_id"), nullable=True
    )
    section_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_sections.section_id"), nullable=True
    )
    chunk_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("document_chunks.chunk_id"), nullable=True
    )
    evidence_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("evidence_spans.evidence_id"), nullable=True
    )
    mention_text: Mapped[str] = mapped_column(String)
    normalized_text: Mapped[str | None] = mapped_column(String, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    extraction_method: Mapped[str] = mapped_column(String, default="dictionary")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
