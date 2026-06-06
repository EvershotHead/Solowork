"""Policy models – core policy intelligence data models."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UUID


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PolicyProfile(Base):
    __tablename__ = "policy_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    policy_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    document_id: Mapped[str] = mapped_column(
        String, ForeignKey("documents.document_id"), index=True
    )
    current_version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    source_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    source_external_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    policy_title: Mapped[str] = mapped_column(String, index=True)
    short_title: Mapped[str | None] = mapped_column(String, nullable=True)
    document_number: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    document_type: Mapped[str] = mapped_column(String, index=True, default="unknown")
    legal_level: Mapped[str] = mapped_column(String, index=True, default="unknown")
    validity_status: Mapped[str] = mapped_column(String, index=True, default="unknown")
    policy_orientation: Mapped[str] = mapped_column(String, default="unknown")
    policy_intensity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    policy_intensity_version: Mapped[str | None] = mapped_column(String, nullable=True)
    primary_issuer_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    repeal_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    geographic_scope: Mapped[str | None] = mapped_column(String, nullable=True)
    is_jointly_issued: Mapped[bool] = mapped_column(Boolean, default=False)
    is_interpretation: Mapped[bool] = mapped_column(Boolean, default=False)
    is_draft: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    manual_review_status: Mapped[str] = mapped_column(String, default="unreviewed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=_utcnow, nullable=True
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PolicyIssuer(Base):
    __tablename__ = "policy_issuers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    issuer_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    canonical_name: Mapped[str] = mapped_column(String, index=True)
    short_name: Mapped[str | None] = mapped_column(String, nullable=True)
    issuer_type: Mapped[str] = mapped_column(String, default="other")
    administrative_level: Mapped[str] = mapped_column(String, default="unknown")
    parent_issuer_id: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    aliases_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    region_code: Mapped[str | None] = mapped_column(String, nullable=True)
    official_url: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=_utcnow, nullable=True
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PolicyIssuerLink(Base):
    __tablename__ = "policy_issuer_links"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    policy_id: Mapped[str] = mapped_column(
        String, ForeignKey("policy_profiles.policy_id"), index=True
    )
    issuer_id: Mapped[str] = mapped_column(
        String, ForeignKey("policy_issuers.issuer_id"), index=True
    )
    role: Mapped[str] = mapped_column(String, default="unknown")
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    evidence_id: Mapped[str | None] = mapped_column(String, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    extraction_method: Mapped[str] = mapped_column(String, default="rule")
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class PolicyClassification(Base):
    __tablename__ = "policy_classifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    classification_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    policy_id: Mapped[str] = mapped_column(
        String, ForeignKey("policy_profiles.policy_id"), index=True
    )
    classification_type: Mapped[str] = mapped_column(String, index=True)
    classification_code: Mapped[str] = mapped_column(String, index=True)
    classification_label: Mapped[str] = mapped_column(String)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    extraction_method: Mapped[str] = mapped_column(String, default="rule")
    evidence_ids_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=_utcnow, nullable=True
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PolicyRelation(Base):
    __tablename__ = "policy_relations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    relation_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    source_policy_id: Mapped[str] = mapped_column(
        String, ForeignKey("policy_profiles.policy_id"), index=True
    )
    target_policy_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("policy_profiles.policy_id"), nullable=True, index=True
    )
    relation_type: Mapped[str] = mapped_column(String, index=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_ids_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    referenced_title: Mapped[str | None] = mapped_column(String, nullable=True)
    referenced_document_number: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolution_status: Mapped[str] = mapped_column(String, default="resolved")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PolicyExtractionRun(Base):
    __tablename__ = "policy_extraction_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    extraction_run_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    policy_id: Mapped[str] = mapped_column(String, index=True)
    version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    extractor_name: Mapped[str] = mapped_column(String)
    extractor_version: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="pending")
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    result_summary_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    warnings_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class PolicyIntensityResult(Base):
    __tablename__ = "policy_intensity_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    intensity_result_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    policy_id: Mapped[str] = mapped_column(String, index=True)
    version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    score: Mapped[float] = mapped_column(Float)
    score_version: Mapped[str] = mapped_column(String)
    feature_values_json: Mapped[dict] = mapped_column(JSON)
    explanation_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    evidence_ids_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class PolicyComparison(Base):
    __tablename__ = "policy_comparisons"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    comparison_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    left_policy_id: Mapped[str] = mapped_column(String, index=True)
    right_policy_id: Mapped[str] = mapped_column(String, index=True)
    left_version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    right_version_id: Mapped[str | None] = mapped_column(String, nullable=True)
    comparison_type: Mapped[str] = mapped_column(String, default="manual")
    summary_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    diff_path: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
