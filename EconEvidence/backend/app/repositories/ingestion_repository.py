"""Ingestion repository – data access for IngestionJob model."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ingestion import IngestionJob
from app.repositories.base import BaseRepository


class IngestionRepository(BaseRepository[IngestionJob]):
    """Repository for IngestionJob CRUD and job-specific queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(IngestionJob, session)

    def get_by_job_id(self, job_id: str) -> IngestionJob | None:
        """Look up an ingestion job by its business identifier ``job_id``."""
        return self.get_by_business_id("job_id", job_id)

    def list_jobs(
        self,
        *,
        status: str | None = None,
        source_id: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[IngestionJob], int]:
        """Return a filtered, paginated list of ingestion jobs and the total count."""
        base = select(IngestionJob)

        if status is not None:
            base = base.where(IngestionJob.status == status)
        if source_id is not None:
            base = base.where(IngestionJob.source_id == source_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        data_stmt = base.order_by(IngestionJob.created_at.desc()).offset(offset).limit(limit)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    def create_job(self, **kwargs: Any) -> IngestionJob:
        """Create a new ingestion job."""
        return self.create(**kwargs)

    def update_job_status(
        self, job_id: str, status: str, **kwargs: Any
    ) -> IngestionJob | None:
        """Update the status (and optional extra fields) of an ingestion job."""
        job = self.get_by_job_id(job_id)
        if job is None:
            return None
        job.status = status
        for key, value in kwargs.items():
            if hasattr(job, key):
                setattr(job, key, value)
        self.session.flush()
        return job

    def update_job_progress(
        self, job_id: str, current_step: str, progress: float
    ) -> IngestionJob | None:
        """Update the current step and progress of an ingestion job."""
        job = self.get_by_job_id(job_id)
        if job is None:
            return None
        job.current_step = current_step
        job.progress = progress
        self.session.flush()
        return job
