"""Base repository – generic CRUD operations over SQLAlchemy 2.x models."""

from __future__ import annotations

import uuid
from typing import Any, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic repository providing common CRUD for any SQLAlchemy model."""

    def __init__(self, model_class: type[ModelType], session: Session) -> None:
        self.model_class = model_class
        self.session = session

    # ── Read ───────────────────────────────────────────────────────────────

    def get_by_id(self, id: uuid.UUID) -> ModelType | None:
        """Retrieve a record by its primary-key UUID."""
        return self.session.get(self.model_class, id)

    def get_by_business_id(self, business_id_field: str, business_id: str) -> ModelType | None:
        """Retrieve a record by a business-identifier column (e.g. source_id)."""
        column = getattr(self.model_class, business_id_field, None)
        if column is None:
            return None
        stmt = select(self.model_class).where(column == business_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def list(self, offset: int = 0, limit: int = 20, **filters: Any) -> list[ModelType]:
        """Return a paginated list of records matching optional filters."""
        stmt = select(self.model_class)
        for key, value in filters.items():
            column = getattr(self.model_class, key, None)
            if column is not None:
                stmt = stmt.where(column == value)
        stmt = stmt.offset(offset).limit(limit)
        return list(self.session.execute(stmt).scalars().all())

    def count(self, **filters: Any) -> int:
        """Count records matching optional filters."""
        stmt = select(func.count()).select_from(self.model_class)
        for key, value in filters.items():
            column = getattr(self.model_class, key, None)
            if column is not None:
                stmt = stmt.where(column == value)
        return self.session.execute(stmt).scalar_one()

    # ── Create ─────────────────────────────────────────────────────────────

    def create(self, **kwargs: Any) -> ModelType:
        """Create a new record and add it to the session."""
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    # ── Update ─────────────────────────────────────────────────────────────

    def update(self, id: uuid.UUID, **kwargs: Any) -> ModelType | None:
        """Update an existing record by primary-key UUID. Returns None if not found."""
        instance = self.get_by_id(id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    # ── Delete ─────────────────────────────────────────────────────────────

    def delete(self, id: uuid.UUID) -> bool:
        """Hard-delete a record by primary-key UUID. Returns True if deleted."""
        instance = self.get_by_id(id)
        if instance is None:
            return False
        self.session.delete(instance)
        self.session.flush()
        return True
