"""SQLAlchemy 2.x database setup."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


# Re-export PostgreSQL UUID type so models can use it easily.
UUID = PG_UUID


@lru_cache
def _get_engine():
    """Create and cache the SQLAlchemy engine (lazy – only built on first use)."""
    settings = get_settings()
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


@lru_cache
def _get_session_factory() -> sessionmaker:
    """Create and cache the session factory bound to the engine."""
    return sessionmaker(
        bind=_get_engine(),
        autocommit=False,
        autoflush=False,
    )


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session and ensures cleanup."""
    SessionLocal = _get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
