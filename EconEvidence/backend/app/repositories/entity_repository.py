"""Entity repository – data access for Entity and EntityMention models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entity import Entity, EntityMention
from app.repositories.base import BaseRepository


class EntityRepository(BaseRepository[Entity]):
    """Repository for Entity CRUD and entity-specific queries."""

    def __init__(self, session: Session) -> None:
        super().__init__(Entity, session)

    # ── Business-ID lookup ────────────────────────────────────────────────

    def get_by_entity_id(self, entity_id: str) -> Entity | None:
        """Look up an entity by its business identifier ``entity_id``."""
        return self.get_by_business_id("entity_id", entity_id)

    # ── Name lookups ──────────────────────────────────────────────────────

    def find_by_name(self, name: str, entity_type: str | None = None) -> Entity | None:
        """Find an entity by canonical name, optionally filtered by type."""
        stmt = select(Entity).where(Entity.canonical_name == name)
        if entity_type is not None:
            stmt = stmt.where(Entity.entity_type == entity_type)
        return self.session.execute(stmt).scalar_one_or_none()

    def find_by_normalized_name(self, normalized_name: str) -> Entity | None:
        """Find an entity by its normalized name."""
        stmt = select(Entity).where(Entity.normalized_name == normalized_name)
        return self.session.execute(stmt).scalar_one_or_none()

    # ── Filtered listing ──────────────────────────────────────────────────

    def list_entities(
        self,
        *,
        entity_type: str | None = None,
        query: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Entity], int]:
        """Return a filtered, paginated list of entities and the total count."""
        base = select(Entity)

        if entity_type is not None:
            base = base.where(Entity.entity_type == entity_type)
        if query is not None:
            base = base.where(Entity.canonical_name.ilike(f"%{query}%"))

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        data_stmt = base.offset(offset).limit(limit)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    # ── Create ────────────────────────────────────────────────────────────

    def create_entity(self, **kwargs: Any) -> Entity:
        """Create a new entity."""
        return self.create(**kwargs)

    def create_mention(self, **kwargs: Any) -> EntityMention:
        """Create a new entity mention."""
        instance = EntityMention(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    # ── Mention helpers ───────────────────────────────────────────────────

    def get_mentions(
        self, entity_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[EntityMention], int]:
        """Return paginated mentions for a given entity and the total count."""
        base = select(EntityMention).where(EntityMention.entity_id == entity_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        data_stmt = base.offset(offset).limit(limit)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    def get_entity_mention_count(self, entity_id: str) -> int:
        """Count total mentions for a given entity."""
        stmt = (
            select(func.count())
            .select_from(EntityMention)
            .where(EntityMention.entity_id == entity_id)
        )
        return self.session.execute(stmt).scalar_one()

    def get_entity_document_count(self, entity_id: str) -> int:
        """Count distinct documents in which an entity is mentioned."""
        stmt = (
            select(func.count(func.distinct(EntityMention.document_id)))
            .select_from(EntityMention)
            .where(EntityMention.entity_id == entity_id)
        )
        return self.session.execute(stmt).scalar_one()
