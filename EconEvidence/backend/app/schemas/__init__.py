"""Schemas package – Pydantic v2 request/response models for the API."""

from app.schemas.common import (
    DashboardSummary,
    HealthResponse,
    PaginatedResponse,
    PaginationParams,
    ReadinessResponse,
    StatusBadge,
)
from app.schemas.document import (
    DocumentChunkResponse,
    DocumentCreate,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentSectionResponse,
    DocumentVersionResponse,
)
from app.schemas.entity import (
    EntityListResponse,
    EntityMentionListResponse,
    EntityMentionResponse,
    EntityResponse,
)
from app.schemas.evidence import (
    CitationFormat,
    EvidenceCreate,
    EvidenceListResponse,
    EvidenceResponse,
    EvidenceUpdate,
)
from app.schemas.ingestion import (
    FileUploadResponse,
    IngestionJobListResponse,
    IngestionJobResponse,
    SampleImportRequest,
    SampleImportResponse,
    SampleType,
    UrlImportRequest,
    UrlImportResponse,
)
from app.schemas.search import (
    SearchMode,
    SearchRequest,
    SearchResponse,
    SearchResultEntity,
    SearchResultItem,
    SearchSuggestion,
)
from app.schemas.source import (
    SourceCreate,
    SourceResponse,
    SourceTestResult,
    SourceUpdate,
)
from app.schemas.policy import (
    ManualReviewStatus,
    PolicyAttachmentResponse,
    PolicyClassificationResponse,
    PolicyDashboardResponse,
    PolicyDetailResponse,
    PolicyDocumentType,
    PolicyExtractRequest,
    PolicyIntensityResponse,
    PolicyIssuerLinkResponse,
    PolicyIssuerResponse,
    PolicyLegalLevel,
    PolicyListQuery,
    PolicyListResponse,
    PolicyOrientation,
    PolicyProfileResponse,
    PolicyRelationResponse,
    PolicyReviewRequest,
    PolicyTimelineEvent,
    PolicyTimelineResponse,
    PolicyValidityStatus,
)
from app.schemas.policy_source import (
    AdapterInfo,
    DiscoveredItemResponse,
    SyncRequest,
    SyncRunResponse,
)
from app.schemas.policy_classification import (
    ClassificationResult,
    TaxonomyNode,
    TaxonomyResponse,
)
from app.schemas.policy_comparison import (
    ComparisonRequest,
    ComparisonResponse,
    DiffSection,
)
from app.schemas.policy_export import (
    PolicyExportRequest,
    PolicyExportResponse,
)

__all__ = [
    # common
    "DashboardSummary",
    "HealthResponse",
    "PaginatedResponse",
    "PaginationParams",
    "ReadinessResponse",
    "StatusBadge",
    # document
    "DocumentChunkResponse",
    "DocumentCreate",
    "DocumentDetailResponse",
    "DocumentListResponse",
    "DocumentResponse",
    "DocumentSectionResponse",
    "DocumentVersionResponse",
    # entity
    "EntityListResponse",
    "EntityMentionListResponse",
    "EntityMentionResponse",
    "EntityResponse",
    # evidence
    "CitationFormat",
    "EvidenceCreate",
    "EvidenceListResponse",
    "EvidenceResponse",
    "EvidenceUpdate",
    # ingestion
    "FileUploadResponse",
    "IngestionJobListResponse",
    "IngestionJobResponse",
    "SampleImportRequest",
    "SampleImportResponse",
    "SampleType",
    "UrlImportRequest",
    "UrlImportResponse",
    # search
    "SearchMode",
    "SearchRequest",
    "SearchResponse",
    "SearchResultEntity",
    "SearchResultItem",
    "SearchSuggestion",
    # source
    "SourceCreate",
    "SourceResponse",
    "SourceTestResult",
    "SourceUpdate",
    # policy
    "ManualReviewStatus",
    "PolicyAttachmentResponse",
    "PolicyClassificationResponse",
    "PolicyDashboardResponse",
    "PolicyDetailResponse",
    "PolicyDocumentType",
    "PolicyExtractRequest",
    "PolicyIntensityResponse",
    "PolicyIssuerLinkResponse",
    "PolicyIssuerResponse",
    "PolicyLegalLevel",
    "PolicyListQuery",
    "PolicyListResponse",
    "PolicyOrientation",
    "PolicyProfileResponse",
    "PolicyRelationResponse",
    "PolicyReviewRequest",
    "PolicyTimelineEvent",
    "PolicyTimelineResponse",
    "PolicyValidityStatus",
    # policy_source
    "AdapterInfo",
    "DiscoveredItemResponse",
    "SyncRequest",
    "SyncRunResponse",
    # policy_classification
    "ClassificationResult",
    "TaxonomyNode",
    "TaxonomyResponse",
    # policy_comparison
    "ComparisonRequest",
    "ComparisonResponse",
    "DiffSection",
    # policy_export
    "PolicyExportRequest",
    "PolicyExportResponse",
]
