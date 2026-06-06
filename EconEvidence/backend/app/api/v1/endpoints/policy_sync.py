"""Policy sync endpoints – sync run listing, detail, and discovered items."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import DocumentNotFoundError
from app.repositories.policy_sync_repository import PolicySyncRepository
from app.schemas.common import PaginatedResponse
from app.schemas.policy_source import DiscoveredItemResponse, SyncRunResponse

router = APIRouter()


@router.get("/runs", response_model=PaginatedResponse[SyncRunResponse])
async def list_sync_runs(
    source_id: str | None = None,
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SyncRunResponse]:
    """List sync runs with optional filters.

    Supports filtering by source_id and status, with pagination.
    """
    repo = PolicySyncRepository(session=db)
    items, total = repo.list_sync_runs(
        source_id=source_id,
        status=status,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[SyncRunResponse](
        total=total,
        page=page,
        page_size=page_size,
        items=[SyncRunResponse.model_validate(r) for r in items],
    )


@router.get("/runs/{sync_run_id}", response_model=SyncRunResponse)
async def get_sync_run(
    sync_run_id: str,
    db: Session = Depends(get_db),
) -> SyncRunResponse:
    """Get sync run detail by ID.

    Returns the full sync run record including counts, duration,
    and any error messages.
    """
    repo = PolicySyncRepository(session=db)
    sync_run = repo.get_sync_run(sync_run_id)
    if sync_run is None:
        raise DocumentNotFoundError(
            message=f"Sync run '{sync_run_id}' not found",
            details={"sync_run_id": sync_run_id},
        )
    return SyncRunResponse.model_validate(sync_run)


@router.get("/runs/{sync_run_id}/items", response_model=PaginatedResponse[DiscoveredItemResponse])
async def get_sync_run_items(
    sync_run_id: str,
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DiscoveredItemResponse]:
    """Get discovered items for a sync run.

    Returns paginated list of items discovered during the sync,
    with optional status filter.
    """
    repo = PolicySyncRepository(session=db)

    # Verify sync run exists
    sync_run = repo.get_sync_run(sync_run_id)
    if sync_run is None:
        raise DocumentNotFoundError(
            message=f"Sync run '{sync_run_id}' not found",
            details={"sync_run_id": sync_run_id},
        )

    items, total = repo.list_discovered_items(
        sync_run_id=sync_run_id,
        status=status,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[DiscoveredItemResponse](
        total=total,
        page=page,
        page_size=page_size,
        items=[DiscoveredItemResponse.model_validate(i) for i in items],
    )
