"""EvidenceService – business logic for evidence span CRUD and retrieval."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.ids import EVIDENCE_PREFIX, generate_id
from app.models.evidence import DocumentChunk, DocumentSection, EvidenceSpan
from app.models.provenance import ProvenanceRecord
from app.repositories.document_repository import DocumentRepository
from app.repositories.evidence_repository import EvidenceRepository

logger = logging.getLogger(__name__)


class EvidenceService:
    """Service for creating, retrieving, updating, and listing evidence spans."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.evidence_repo = EvidenceRepository(session)
        self.document_repo = DocumentRepository(session)

    # ── Create ──────────────────────────────────────────────────────────────

    def create_evidence(self, **kwargs: Any) -> EvidenceSpan:
        """Create an evidence span. Auto-generate evidence_id if not provided."""
        if "evidence_id" not in kwargs:
            kwargs["evidence_id"] = generate_id(EVIDENCE_PREFIX)

        # Set defaults for optional fields
        kwargs.setdefault("evidence_type", "other")
        kwargs.setdefault("extraction_method", "parser")
        kwargs.setdefault("confidence", 1.0)
        kwargs.setdefault("verified", False)

        evidence = self.evidence_repo.create_evidence(**kwargs)
        logger.info("Created evidence %s", evidence.evidence_id)
        return evidence

    # ── Read ────────────────────────────────────────────────────────────────

    def get_evidence(self, evidence_id: str) -> dict[str, Any] | None:
        """Get evidence with full context: document info, location, provenance.

        Returns dict matching EvidenceResponse schema or ``None`` if not found.
        """
        evidence = self.evidence_repo.get_by_evidence_id(evidence_id)
        if evidence is None:
            return None

        # Fetch associated document
        document = self.document_repo.get_by_document_id(evidence.document_id)

        # Fetch associated section for section_title
        section_title: str | None = None
        if evidence.section_id:
            stmt = select(DocumentSection).where(
                DocumentSection.section_id == evidence.section_id
            )
            section = self.session.execute(stmt).scalar_one_or_none()
            if section is not None:
                section_title = section.title

        # Fetch provenance records
        prov_stmt = (
            select(ProvenanceRecord)
            .where(
                ProvenanceRecord.resource_type == "evidence",
                ProvenanceRecord.resource_id == evidence_id,
            )
            .order_by(ProvenanceRecord.created_at)
        )
        provenance_records = list(self.session.execute(prov_stmt).scalars().all())

        provenance_list = [
            {
                "provenance_id": p.provenance_id,
                "source_id": p.source_id,
                "source_url": p.source_url,
                "acquired_by": p.acquired_by,
                "acquired_at": p.acquired_at.isoformat() if p.acquired_at else None,
                "parser_name": p.parser_name,
                "parser_version": p.parser_version,
                "model_name": p.model_name,
                "prompt_version": p.prompt_version,
                "operation": p.operation,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in provenance_records
        ]

        return {
            "evidence_id": evidence.evidence_id,
            "document": (
                {
                    "document_id": document.document_id,
                    "title": document.canonical_title,
                    "document_type": document.document_type,
                    "source_url": document.source_url,
                }
                if document is not None
                else None
            ),
            "location": {
                "page_number": evidence.page_number,
                "section_title": section_title,
                "char_start": evidence.char_start,
                "char_end": evidence.char_end,
            },
            "quoted_text": evidence.quoted_text,
            "context_before": evidence.context_before,
            "context_after": evidence.context_after,
            "evidence_type": evidence.evidence_type,
            "extraction_method": evidence.extraction_method,
            "confidence": evidence.confidence,
            "verified": evidence.verified,
            "provenance": provenance_list,
        }

    # ── Update ──────────────────────────────────────────────────────────────

    def update_evidence(self, evidence_id: str, **kwargs: Any) -> EvidenceSpan | None:
        """Update evidence (mainly verified flag and metadata)."""
        evidence = self.evidence_repo.get_by_evidence_id(evidence_id)
        if evidence is None:
            return None

        # Only allow updating specific fields
        allowed_fields = {"verified", "metadata_json", "confidence", "context_before", "context_after"}
        for key, value in kwargs.items():
            if key in allowed_fields and hasattr(evidence, key):
                setattr(evidence, key, value)

        self.session.flush()
        logger.info("Updated evidence %s", evidence_id)
        return evidence

    # ── List ────────────────────────────────────────────────────────────────

    def list_evidence(
        self,
        document_id: str | None = None,
        evidence_type: str | None = None,
        extraction_method: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[EvidenceSpan], int]:
        """List evidence with pagination."""
        return self.evidence_repo.list_evidence(
            document_id=document_id,
            evidence_type=evidence_type,
            extraction_method=extraction_method,
            offset=offset,
            limit=limit,
        )

    # ── Create from chunk ───────────────────────────────────────────────────

    def create_evidence_from_chunk(
        self,
        chunk: DocumentChunk,
        document_id: str,
        version_id: str,
    ) -> EvidenceSpan:
        """Create an evidence span from a document chunk.

        - quoted_text = chunk.text_content (or first 500 chars)
        - Set page_number, char_start, char_end from chunk
        - evidence_type = "extracted_fact"
        - extraction_method = "parser"
        """
        quoted_text = chunk.text_content
        if len(quoted_text) > 500:
            quoted_text = quoted_text[:500]

        # Determine page_number from chunk
        page_number = chunk.page_start

        # Fetch section_title for context
        section_id = chunk.section_id

        return self.create_evidence(
            document_id=document_id,
            version_id=version_id,
            section_id=section_id,
            chunk_id=chunk.chunk_id,
            page_number=page_number,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
            quoted_text=quoted_text,
            evidence_type="extracted_fact",
            extraction_method="parser",
            confidence=1.0,
            verified=False,
        )
