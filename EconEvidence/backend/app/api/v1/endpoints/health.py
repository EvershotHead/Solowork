"""Health and readiness check endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Basic liveness health check."""
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/readiness", response_model=ReadinessResponse)
async def readiness_check(
    settings: Settings = Depends(get_settings),
    db=Depends(get_db),
) -> ReadinessResponse:
    """Check if the application is ready to serve requests.

    Verifies database connectivity and storage directory access.
    """
    db_ok = False
    storage_ok = False

    # Try to connect to database
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    # Try to access storage directory
    try:
        from pathlib import Path

        storage_root = Path(settings.STORAGE_ROOT)
        storage_root.mkdir(parents=True, exist_ok=True)
        storage_ok = storage_root.is_dir()
    except Exception:
        storage_ok = False

    overall = "ready" if (db_ok and storage_ok) else "not_ready"

    return ReadinessResponse(
        status=overall,
        database=db_ok,
        storage=storage_ok,
    )
