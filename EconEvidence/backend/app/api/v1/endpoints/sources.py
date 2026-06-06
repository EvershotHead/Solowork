"""Source management endpoints – CRUD and connectivity testing."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import SourceNotFoundError
from app.schemas.source import SourceCreate, SourceResponse, SourceTestResult, SourceUpdate
from app.services.sources.registry import SourceRegistry

router = APIRouter()


@router.get("", response_model=list[SourceResponse])
async def list_sources(
    source_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[SourceResponse]:
    """List all sources with optional type filter."""
    registry = SourceRegistry(session=db)
    sources = registry.list_sources(source_type=source_type)
    return [SourceResponse.model_validate(s) for s in sources]


@router.post("", response_model=SourceResponse, status_code=201)
async def create_source(
    payload: SourceCreate,
    db: Session = Depends(get_db),
) -> SourceResponse:
    """Create a new data source."""
    registry = SourceRegistry(session=db)
    source = registry.create_source(**payload.model_dump())
    db.commit()
    return SourceResponse.model_validate(source)


@router.get("/{source_id}", response_model=SourceResponse)
async def get_source(
    source_id: str,
    db: Session = Depends(get_db),
) -> SourceResponse:
    """Get a source by its ID."""
    registry = SourceRegistry(session=db)
    source = registry.get_source(source_id)
    if source is None:
        raise SourceNotFoundError(
            message=f"Source '{source_id}' not found",
            details={"source_id": source_id},
        )
    return SourceResponse.model_validate(source)


@router.patch("/{source_id}", response_model=SourceResponse)
async def update_source(
    source_id: str,
    payload: SourceUpdate,
    db: Session = Depends(get_db),
) -> SourceResponse:
    """Partially update a source."""
    registry = SourceRegistry(session=db)
    update_data = payload.model_dump(exclude_unset=True)
    source = registry.update_source(source_id, **update_data)
    if source is None:
        raise SourceNotFoundError(
            message=f"Source '{source_id}' not found",
            details={"source_id": source_id},
        )
    db.commit()
    return SourceResponse.model_validate(source)


@router.post("/{source_id}/test", response_model=SourceTestResult)
async def test_source(
    source_id: str,
    db: Session = Depends(get_db),
) -> SourceTestResult:
    """Test source connectivity."""
    registry = SourceRegistry(session=db)
    result = registry.test_source(source_id)
    return SourceTestResult.model_validate(result)
