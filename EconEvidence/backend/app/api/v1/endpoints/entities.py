"""Entity endpoints – list entities, get entity detail, get entity mentions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.entity_repository import EntityRepository
from app.schemas.entity import (
    EntityListResponse,
    EntityMentionListResponse,
    EntityMentionResponse,
    EntityResponse,
)

router = APIRouter()


@router.get("", response_model=EntityListResponse)
async def list_entities(
    entity_type: str | None = None,
    query: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> EntityListResponse:
    """List entities with optional type filter and text search."""
    repo = EntityRepository(session=db)
    offset = (page - 1) * page_size
    items, total = repo.list_entities(
        entity_type=entity_type,
        query=query,
        offset=offset,
        limit=page_size,
    )

    # Enrich with mention_count and document_count
    entity_responses: list[EntityResponse] = []
    for entity in items:
        mention_count = repo.get_entity_mention_count(entity.entity_id)
        document_count = repo.get_entity_document_count(entity.entity_id)
        resp = EntityResponse.model_validate(entity)
        resp.mention_count = mention_count
        resp.document_count = document_count
        entity_responses.append(resp)

    return EntityListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=entity_responses,
    )


@router.get("/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: str,
    db: Session = Depends(get_db),
) -> EntityResponse:
    """Get entity detail by ID."""
    repo = EntityRepository(session=db)
    entity = repo.get_by_entity_id(entity_id)
    if entity is None:
        from app.core.exceptions import DocumentNotFoundError

        raise DocumentNotFoundError(
            message=f"Entity '{entity_id}' not found",
            details={"entity_id": entity_id},
        )

    mention_count = repo.get_entity_mention_count(entity_id)
    document_count = repo.get_entity_document_count(entity_id)

    resp = EntityResponse.model_validate(entity)
    resp.mention_count = mention_count
    resp.document_count = document_count
    return resp


@router.get("/{entity_id}/mentions", response_model=EntityMentionListResponse)
async def get_entity_mentions(
    entity_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> EntityMentionListResponse:
    """Get paginated mentions for a given entity."""
    repo = EntityRepository(session=db)
    entity = repo.get_by_entity_id(entity_id)
    if entity is None:
        from app.core.exceptions import DocumentNotFoundError

        raise DocumentNotFoundError(
            message=f"Entity '{entity_id}' not found",
            details={"entity_id": entity_id},
        )

    offset = (page - 1) * page_size
    items, total = repo.get_mentions(
        entity_id=entity_id,
        offset=offset,
        limit=page_size,
    )

    return EntityMentionListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[EntityMentionResponse.model_validate(m) for m in items],
    )
