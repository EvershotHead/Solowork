"""ORM models – importing here registers every model with Base.metadata."""

from app.models.source import Source
from app.models.document import Document
from app.models.ingestion import DocumentVersion, IngestionJob
from app.models.evidence import DocumentSection, DocumentChunk, EvidenceSpan
from app.models.entity import Entity, EntityMention
from app.models.provenance import ProvenanceRecord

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
]
