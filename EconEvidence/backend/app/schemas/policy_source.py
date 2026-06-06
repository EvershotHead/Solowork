"""Policy source schemas – adapter info, sync runs, cursors, and discovered items."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Adapter info ─────────────────────────────────────────────────────────

class AdapterInfo(BaseModel):
    """Metadata about a policy source adapter."""

    model_config = ConfigDict(populate_by_name=True)

    adapter_name: str
    display_name: str
    source_id: str | None = None
    description: str | None = None
    version: str
    enabled: bool = True
    supports_incremental_sync: bool = True
    supports_attachments: bool = True
    last_test_status: str | None = None


# ── Sync request ─────────────────────────────────────────────────────────

class SyncRequest(BaseModel):
    """Payload for triggering a sync run."""

    model_config = ConfigDict(populate_by_name=True)

    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    dry_run: bool = False
    reset_cursor: bool = False


# ── Sync response ────────────────────────────────────────────────────────

class SyncRunResponse(BaseModel):
    """Sync run representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    sync_run_id: str
    source_id: str
    adapter_name: str
    status: str
    triggered_by: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = None
    discovered_count: int = 0
    created_count: int = 0
    updated_count: int = 0
    duplicate_count: int = 0
    failed_count: int = 0
    attachment_count: int = 0
    error_message: str | None = None
    warnings: list[str] = Field(default_factory=list)


class DiscoveredItemResponse(BaseModel):
    """Discovered item representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    discovery_id: str
    title: str
    detail_url: str | None = None
    publish_date: date | None = None
    status: str
    document_id: str | None = None
    error_message: str | None = None
