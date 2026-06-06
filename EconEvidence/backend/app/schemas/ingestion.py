"""Ingestion schemas – file upload, URL import, sample import, job status."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


# ── File upload ───────────────────────────────────────────────────────────

class FileUploadResponse(BaseModel):
    """Response after a file has been accepted for ingestion."""

    model_config = ConfigDict(from_attributes=True)

    job_id: str
    status: str
    file_name: str


# ── URL import ────────────────────────────────────────────────────────────

class UrlImportRequest(BaseModel):
    """Payload for importing a document from a URL."""

    model_config = ConfigDict(populate_by_name=True)

    url: str = Field(description="要导入的URL")
    source_id: Optional[str] = Field(default=None, description="关联数据源ID")
    document_type: str = Field(default="webpage", description="文档类型")
    access_policy: str = Field(default="public", description="访问策略")
    respect_robots: bool = Field(default=True, description="是否遵守 robots.txt")


class UrlImportResponse(BaseModel):
    """Response after a URL has been accepted for ingestion."""

    model_config = ConfigDict(from_attributes=True)

    job_id: str
    status: str
    url: str


# ── Sample import ─────────────────────────────────────────────────────────

class SampleType(str, Enum):
    """Available sample data types."""

    policy = "policy"
    annual_report = "annual_report"
    academic_paper = "academic_paper"
    all = "all"


class SampleImportRequest(BaseModel):
    """Payload for importing sample data."""

    model_config = ConfigDict(populate_by_name=True)

    sample_type: SampleType = Field(description="样本类型")


class SampleImportResponse(BaseModel):
    """Response after sample import has been initiated."""

    model_config = ConfigDict(from_attributes=True)

    job_ids: list[str] = Field(default_factory=list, description="创建的任务ID列表")
    status: str


# ── Job status ────────────────────────────────────────────────────────────

class IngestionJobResponse(BaseModel):
    """Full ingestion job representation."""

    model_config = ConfigDict(from_attributes=True)

    job_id: str
    job_type: str
    status: str = "pending"
    source_id: Optional[str] = None
    input_type: Optional[str] = None
    input_reference: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_step: Optional[str] = None
    progress: float = 0.0
    result_document_id: Optional[str] = None
    result_version_id: Optional[str] = None
    error_message: Optional[str] = None
    warnings_json: Optional[dict] = None
    created_at: datetime
    updated_at: datetime
    metadata_json: Optional[dict] = None


class IngestionJobListResponse(PaginatedResponse[IngestionJobResponse]):
    """Paginated ingestion job list."""

    pass
