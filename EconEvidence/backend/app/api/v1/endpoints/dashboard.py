"""Dashboard endpoint – summary statistics."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import EvidenceSpan
from app.models.ingestion import IngestionJob
from app.models.source import Source
from app.schemas.common import DashboardSummary

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    db: Session = Depends(get_db),
) -> DashboardSummary:
    """Get dashboard summary with key metrics."""
    total_documents = db.execute(
        select(func.count()).select_from(Document).where(Document.is_deleted.is_(False))
    ).scalar_one()

    parsed_documents = db.execute(
        select(func.count())
        .select_from(Document)
        .where(
            Document.is_deleted.is_(False),
            Document.processing_status == "completed",
        )
    ).scalar_one()

    processing_jobs = db.execute(
        select(func.count())
        .select_from(IngestionJob)
        .where(IngestionJob.status.in_(["pending", "processing"]))
    ).scalar_one()

    failed_jobs = db.execute(
        select(func.count())
        .select_from(IngestionJob)
        .where(IngestionJob.status == "failed")
    ).scalar_one()

    source_count = db.execute(
        select(func.count()).select_from(Source)
    ).scalar_one()

    evidence_count = db.execute(
        select(func.count()).select_from(EvidenceSpan)
    ).scalar_one()

    entity_count = db.execute(
        select(func.count()).select_from(Entity)
    ).scalar_one()

    return DashboardSummary(
        total_documents=total_documents,
        parsed_documents=parsed_documents,
        processing_jobs=processing_jobs,
        failed_jobs=failed_jobs,
        source_count=source_count,
        evidence_count=evidence_count,
        entity_count=entity_count,
    )
