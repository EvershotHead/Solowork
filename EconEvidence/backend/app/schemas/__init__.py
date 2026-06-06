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
]
