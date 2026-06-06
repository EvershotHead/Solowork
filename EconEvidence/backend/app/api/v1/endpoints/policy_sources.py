"""Policy source endpoints – adapter listing, testing, and source sync."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import SourceNotFoundError, ValidationError
from app.schemas.policy_source import AdapterInfo, SyncRequest, SyncRunResponse
from app.services.policy.adapters.registry import PolicyAdapterRegistry
from app.services.policy.policy_service import PolicyService

router = APIRouter()


@router.get("/adapters", response_model=list[AdapterInfo])
async def list_adapters(
    settings: Settings = Depends(get_settings),
) -> list[AdapterInfo]:
    """List all available policy source adapters.

    Returns adapter metadata including name, version, capabilities,
    and current enabled status.
    """
    registry = PolicyAdapterRegistry()
    registry.register_default_adapters(settings=settings)
    adapters = registry.list_adapters()
    return [AdapterInfo.model_validate(a) for a in adapters]


@router.post("/adapters/{adapter_name}/test")
async def test_adapter(
    adapter_name: str,
    settings: Settings = Depends(get_settings),
) -> dict:
    """Test connectivity for a specific adapter.

    Returns the test result with status, latency, and any warnings.
    Raises 404 if the adapter is not registered.
    """
    registry = PolicyAdapterRegistry()
    registry.register_default_adapters(settings=settings)

    adapter = registry.get(adapter_name)
    if adapter is None:
        raise SourceNotFoundError(
            message=f"Adapter '{adapter_name}' not found",
            details={"adapter_name": adapter_name},
        )

    result = await registry.test_adapter(adapter_name)
    return result.model_dump()


@router.post("/{source_id}/sync", response_model=SyncRunResponse)
async def sync_policy_source(
    source_id: str,
    request: SyncRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SyncRunResponse:
    """Trigger an incremental sync for a policy source.

    Creates a sync run, discovers new items, and imports them.
    Supports dry-run mode and cursor reset.
    """
    service = PolicyService(session=db, settings=settings)
    try:
        sync_run = await service.sync_service.run_sync(
            source_id=source_id,
            date_from=request.date_from,
            date_to=request.date_to,
            limit=request.limit,
            dry_run=request.dry_run,
            reset_cursor=request.reset_cursor,
        )
    except ValueError as exc:
        raise SourceNotFoundError(
            message=str(exc),
            details={"source_id": source_id},
        )
    except RuntimeError as exc:
        raise ValidationError(
            message=str(exc),
            details={"source_id": source_id},
        )
    db.commit()
    return SyncRunResponse.model_validate(sync_run)
