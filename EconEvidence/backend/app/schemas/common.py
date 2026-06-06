"""Common shared schemas – pagination, status badges, dashboard, health."""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


# ── Pagination ────────────────────────────────────────────────────────────

class PaginationParams(BaseModel):
    """Query parameters for paginated endpoints."""

    model_config = ConfigDict(populate_by_name=True)

    page: int = Field(default=1, ge=1, description="页码，从1开始")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""

    model_config = ConfigDict(from_attributes=True)

    total: int = Field(description="总记录数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页条数")
    items: list[T] = Field(description="数据列表")


# ── Status helpers ────────────────────────────────────────────────────────

class StatusBadge(BaseModel):
    """UI-friendly status indicator."""

    model_config = ConfigDict(from_attributes=True)

    status: str
    label: str
    color: str


# ── Dashboard ─────────────────────────────────────────────────────────────

class DashboardSummary(BaseModel):
    """High-level counts for the dashboard."""

    model_config = ConfigDict(from_attributes=True)

    total_documents: int = 0
    parsed_documents: int = 0
    processing_jobs: int = 0
    failed_jobs: int = 0
    source_count: int = 0
    evidence_count: int = 0
    entity_count: int = 0


# ── Health / Readiness ────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    """Liveness probe response."""

    model_config = ConfigDict(from_attributes=True)

    status: str
    version: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Readiness probe response."""

    model_config = ConfigDict(from_attributes=True)

    status: str
    database: bool
    storage: bool
