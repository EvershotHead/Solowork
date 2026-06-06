"""ORM models – importing here registers every model with Base.metadata."""

from app.models.source import Source
from app.models.document import Document
from app.models.ingestion import DocumentVersion, IngestionJob
from app.models.evidence import DocumentSection, DocumentChunk, EvidenceSpan
from app.models.entity import Entity, EntityMention
from app.models.provenance import ProvenanceRecord
from app.models.policy import (
    PolicyProfile,
    PolicyIssuer,
    PolicyIssuerLink,
    PolicyClassification,
    PolicyRelation,
    PolicyExtractionRun,
    PolicyIntensityResult,
    PolicyComparison,
)
from app.models.policy_sync import (
    PolicySourceSyncRun,
    PolicySourceCursor,
    PolicyDiscoveredItem,
    PolicyAttachment,
)

__all__ = [
    "Source",
    "Document",
    "DocumentVersion",
    "IngestionJob",
    "DocumentSection",
    "DocumentChunk",
    "EvidenceSpan",
    "Entity",
    "EntityMention",
    "ProvenanceRecord",
    "PolicyProfile",
    "PolicyIssuer",
    "PolicyIssuerLink",
    "PolicyClassification",
    "PolicyRelation",
    "PolicyExtractionRun",
    "PolicyIntensityResult",
    "PolicyComparison",
    "PolicySourceSyncRun",
    "PolicySourceCursor",
    "PolicyDiscoveredItem",
    "PolicyAttachment",
]
