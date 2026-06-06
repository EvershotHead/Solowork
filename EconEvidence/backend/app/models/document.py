"""Document model – represents a tracked document."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UUID


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    document_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    source_id: Mapped[str] = mapped_column(
        String, ForeignKey("sources.source_id"), index=True
    )
    canonical_title: Mapped[str] = mapped_column(String, index=True)
    document_type: Mapped[str] = mapped_column(String, index=True)
    language: Mapped[str] = mapped_column(String, default="zh")
    issuer: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    authors_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_number: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    source_url: Mapped[str | None] = mapped_column(String, nullable=True)
    canonical_url: Mapped[str | None] = mapped_column(String, nullable=True)
    current_version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    access_policy: Mapped[str] = mapped_column(String, default="public")
    content_status: Mapped[str] = mapped_column(String, default="metadata_only")
    processing_status: Mapped[str] = mapped_column(
        String, index=True, default="pending"
    )
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # ── Relationships ────────────────────────────────────────────────────
    versions: Mapped[list["DocumentVersion"]] = relationship(
        "DocumentVersion", back_populates="document"
    )
    sections: Mapped[list["DocumentSection"]] = relationship(
        "DocumentSection", back_populates="document"
    )
