"""Policy schemas – request/response models for policy intelligence operations."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── String-constant enums ────────────────────────────────────────────────

class PolicyDocumentType:
    LAW = "law"
    ADMINISTRATIVE_REGULATION = "administrative_regulation"
    DEPARTMENTAL_RULE = "departmental_rule"
    LOCAL_REGULATION = "local_regulation"
    JUDICIAL_INTERPRETATION = "judicial_interpretation"
    NORMATIVE_DOCUMENT = "normative_document"
    PLAN = "plan"
    OPINION = "opinion"
    NOTICE = "notice"
    ANNOUNCEMENT = "announcement"
    GUIDELINE = "guideline"
    STANDARD = "standard"
    OTHER = "other"
    UNKNOWN = "unknown"


class PolicyValidityStatus:
    DRAFT = "draft"
    EFFECTIVE = "effective"
    PARTIALLY_EFFECTIVE = "partially_effective"
    AMENDED = "amended"
    REPEALED = "repealed"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    UNKNOWN = "unknown"


class PolicyOrientation:
    SUPPORTIVE = "supportive"
    RESTRICTIVE = "restrictive"
    NEUTRAL = "neutral"
    MIXED = "mixed"
    GUIDING = "guiding"
    SUPERVISORY = "supervisory"
    UNKNOWN = "unknown"


class PolicyLegalLevel:
    NATIONAL_LAW = "national_law"
    NATIONAL_REGULATION = "national_regulation"
    DEPARTMENTAL_RULE = "departmental_rule"
    LOCAL_REGULATION = "local_regulation"
    LOCAL_GOVERNMENT_RULE = "local_government_rule"
    NORMATIVE_DOCUMENT = "normative_document"
    OTHER = "other"
    UNKNOWN = "unknown"


class ManualReviewStatus:
    UNREVIEWED = "unreviewed"
    IN_REVIEW = "in_review"
    REVIEWED = "reviewed"
    FLAGGED = "flagged"
    APPROVED = "approved"
    REJECTED = "rejected"


# ── Request schemas ──────────────────────────────────────────────────────

class PolicyListQuery(BaseModel):
    """Query parameters for listing/filtering policies."""

    model_config = ConfigDict(populate_by_name=True)

    query: str | None = None
    issuer_id: str | None = None
    document_type: str | None = None
    legal_level: str | None = None
    validity_status: str | None = None
    orientation: str | None = None
    topic_codes: list[str] = Field(default_factory=list)
    tool_codes: list[str] = Field(default_factory=list)
    industry_codes: list[str] = Field(default_factory=list)
    region_codes: list[str] = Field(default_factory=list)
    publish_date_from: date | None = None
    publish_date_to: date | None = None
    effective_date_from: date | None = None
    effective_date_to: date | None = None
    manual_review_status: str | None = None
    source_id: str | None = None
    is_sample: bool | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: str = "publish_date"
    sort_order: str = "desc"


class PolicyReviewRequest(BaseModel):
    """Payload for manual review of a policy."""

    model_config = ConfigDict(populate_by_name=True)

    manual_review_status: str | None = None
    document_number: str | None = None
    document_type: str | None = None
    legal_level: str | None = None
    validity_status: str | None = None
    policy_orientation: str | None = None
    classification_overrides: list[dict] = Field(default_factory=list)


class PolicyExtractRequest(BaseModel):
    """Payload for triggering extraction on a policy."""

    model_config = ConfigDict(populate_by_name=True)

    force: bool = False
    extractors: list[str] = Field(
        default_factory=lambda: [
            "metadata", "issuer", "document_number", "dates",
            "classification", "orientation", "intensity", "relations",
        ]
    )


# ── Response schemas ─────────────────────────────────────────────────────

class PolicyIssuerResponse(BaseModel):
    """Policy issuer representation."""

    model_config = ConfigDict(from_attributes=True)

    issuer_id: str
    canonical_name: str
    short_name: str | None = None
    issuer_type: str
    administrative_level: str
    aliases_json: list | None = None


class PolicyIssuerLinkResponse(BaseModel):
    """Policy-issuer link representation with issuer details."""

    model_config = ConfigDict(from_attributes=True)

    issuer_id: str
    role: str
    order_index: int
    confidence: float
    extraction_method: str
    verified: bool
    canonical_name: str | None = None
    short_name: str | None = None


class PolicyClassificationResponse(BaseModel):
    """Policy classification representation."""

    model_config = ConfigDict(from_attributes=True)

    classification_id: str
    classification_type: str
    classification_code: str
    classification_label: str
    confidence: float
    score: float
    extraction_method: str
    verified: bool


class PolicyRelationResponse(BaseModel):
    """Policy relation representation."""

    model_config = ConfigDict(from_attributes=True)

    relation_id: str
    source_policy_id: str
    target_policy_id: str | None = None
    relation_type: str
    confidence: float
    verified: bool
    referenced_title: str | None = None
    referenced_document_number: str | None = None
    resolution_status: str


class PolicyIntensityResponse(BaseModel):
    """Policy intensity score representation."""

    model_config = ConfigDict(from_attributes=True)

    score: float
    score_version: str
    feature_values_json: dict | None = None
    explanation_json: dict | None = None


class PolicyAttachmentResponse(BaseModel):
    """Policy attachment representation."""

    model_config = ConfigDict(from_attributes=True)

    attachment_id: str
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None
    attachment_type: str
    processing_status: str
    source_url: str | None = None


class PolicyProfileResponse(BaseModel):
    """Policy profile representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    policy_id: str
    document_id: str
    policy_title: str
    short_title: str | None = None
    document_number: str | None = None
    document_type: str
    legal_level: str
    validity_status: str
    policy_orientation: str
    policy_intensity_score: float | None = None
    primary_issuer_id: str | None = None
    publish_date: date | None = None
    issue_date: date | None = None
    effective_date: date | None = None
    expiry_date: date | None = None
    repeal_date: date | None = None
    is_jointly_issued: bool
    is_interpretation: bool
    is_draft: bool
    is_sample: bool
    manual_review_status: str
    source_id: str | None = None
    source_external_id: str | None = None
    created_at: datetime
    updated_at: datetime | None = None


class PolicyDetailResponse(PolicyProfileResponse):
    """Extended policy response with issuers, classifications, relations, intensity, and attachments."""

    issuers: list[PolicyIssuerLinkResponse] = Field(default_factory=list)
    classifications: list[PolicyClassificationResponse] = Field(default_factory=list)
    relations: list[PolicyRelationResponse] = Field(default_factory=list)
    intensity: PolicyIntensityResponse | None = None
    attachments: list[PolicyAttachmentResponse] = Field(default_factory=list)
    document_title: str | None = None
    source_url: str | None = None
    current_version_id: str | None = None


class PolicyListResponse(BaseModel):
    """Paginated policy list."""

    model_config = ConfigDict(from_attributes=True)

    total: int
    page: int
    page_size: int
    items: list[PolicyProfileResponse]


class PolicyDashboardResponse(BaseModel):
    """Policy dashboard with summary statistics and distributions."""

    model_config = ConfigDict(from_attributes=True)

    summary: dict
    recent_policies: list[dict]
    topic_distribution: list[dict]
    tool_distribution: list[dict]
    issuer_distribution: list[dict]
    monthly_policy_counts: list[dict]
    recent_sync_runs: list[dict]
    warnings: list[str] = Field(default_factory=list)


class PolicyTimelineEvent(BaseModel):
    """A single event on the policy timeline."""

    model_config = ConfigDict(from_attributes=True)

    event_id: str
    event_type: str
    event_date: date
    policy_id: str
    title: str
    issuer_names: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)


class PolicyTimelineResponse(BaseModel):
    """Policy timeline response."""

    model_config = ConfigDict(from_attributes=True)

    events: list[PolicyTimelineEvent]
    total: int
