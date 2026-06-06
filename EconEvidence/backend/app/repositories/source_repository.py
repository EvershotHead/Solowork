"""Source repository – data access for Source model."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.source import Source
from app.repositories.base import BaseRepository


class SourceRepository(BaseRepository[Source]):
    """Repository for Source CRUD and source-specific queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(Source, session)

    def get_by_source_id(self, source_id: str) -> Source | None:
        """Look up a source by its business identifier ``source_id``."""
        return self.get_by_business_id("source_id", source_id)

    def get_enabled_sources(self) -> list[Source]:
        """Return all sources that are currently enabled."""
        stmt = select(Source).where(Source.enabled.is_(True))
        return list(self.session.execute(stmt).scalars().all())

    def get_by_source_type(self, source_type: str) -> list[Source]:
        """Return all sources of a given type."""
        stmt = select(Source).where(Source.source_type == source_type)
        return list(self.session.execute(stmt).scalars().all())
