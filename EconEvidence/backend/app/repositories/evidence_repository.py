"""Evidence repository – data access for EvidenceSpan and ProvenanceRecord models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.evidence import EvidenceSpan
from app.models.provenance import ProvenanceRecord
from app.repositories.base import BaseRepository


class EvidenceRepository(BaseRepository[EvidenceSpan]):
    """Repository for EvidenceSpan CRUD and evidence-specific queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(EvidenceSpan, session)

    def get_by_evidence_id(self, evidence_id: str) -> EvidenceSpan | None:
        """Look up an evidence span by its business identifier ``evidence_id``."""
        return self.get_by_business_id("evidence_id", evidence_id)

    def list_evidence(
        self,
        *,
        document_id: str | None = None,
        evidence_type: str | None = None,
        extraction_method: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[EvidenceSpan], int]:
        """Return a filtered, paginated list of evidence spans and the total count."""
        base = select(EvidenceSpan)

        if document_id is not None:
            base = base.where(EvidenceSpan.document_id == document_id)
        if evidence_type is not None:
            base = base.where(EvidenceSpan.evidence_type == evidence_type)
        if extraction_method is not None:
            base = base.where(EvidenceSpan.extraction_method == extraction_method)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        data_stmt = base.offset(offset).limit(limit)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    def create_evidence(self, **kwargs: Any) -> EvidenceSpan:
        """Create a new evidence span."""
        return self.create(**kwargs)

    # ── Provenance ────────────────────────────────────────────────────────

    def create_provenance(self, **kwargs: Any) -> ProvenanceRecord:
        """Create a new provenance record."""
        instance = ProvenanceRecord(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_provenance(
        self, resource_type: str, resource_id: str
    ) -> list[ProvenanceRecord]:
        """Return all provenance records for a given resource."""
        stmt = (
            select(ProvenanceRecord)
            .where(
                ProvenanceRecord.resource_type == resource_type,
                ProvenanceRecord.resource_id == resource_id,
            )
            .order_by(ProvenanceRecord.created_at)
        )
        return list(self.session.execute(stmt).scalars().all())
