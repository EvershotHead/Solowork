"""Source schemas – CRUD and connectivity test."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Create / Update ───────────────────────────────────────────────────────

class SourceCreate(BaseModel):
    """Payload for creating a new source."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="数据源唯一标识名")
    display_name: Optional[str] = Field(default=None, description="展示名称")
    source_type: str = Field(description="数据源类型，如 government, academic, news")
    base_url: Optional[str] = Field(default=None, description="数据源基础URL")
    description: Optional[str] = Field(default=None, description="数据源描述")
    acquisition_method: str = Field(description="获取方式，如 scrape, api, manual")
    access_level: str = Field(description="访问级别，如 public, restricted, private")
    fulltext_policy: str = Field(description="全文获取策略，如 available, partial, unavailable")
    redistribution_policy: Optional[str] = Field(default=None, description="再分发策略")
    terms_url: Optional[str] = Field(default=None, description="使用条款URL")
    robots_status: Optional[str] = Field(default=None, description="robots.txt 状态")
    rate_limit_per_minute: Optional[int] = Field(default=None, description="每分钟请求限制")
    enabled: bool = Field(default=True, description="是否启用")
    metadata_json: Optional[dict] = Field(default=None, description="附加元数据")


class SourceUpdate(BaseModel):
    """Payload for partially updating a source.  All fields optional."""

    model_config = ConfigDict(populate_by_name=True)

    name: Optional[str] = None
    display_name: Optional[str] = None
    source_type: Optional[str] = None
    base_url: Optional[str] = None
    description: Optional[str] = None
    acquisition_method: Optional[str] = None
    access_level: Optional[str] = None
    fulltext_policy: Optional[str] = None
    redistribution_policy: Optional[str] = None
    terms_url: Optional[str] = None
    robots_status: Optional[str] = None
    rate_limit_per_minute: Optional[int] = None
    enabled: Optional[bool] = None
    metadata_json: Optional[dict] = None


# ── Responses ─────────────────────────────────────────────────────────────

class SourceResponse(BaseModel):
    """Full source representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    source_id: str
    name: str
    display_name: Optional[str] = None
    source_type: str
    base_url: Optional[str] = None
    description: Optional[str] = None
    acquisition_method: str
    access_level: str
    fulltext_policy: str
    redistribution_policy: Optional[str] = None
    terms_url: Optional[str] = None
    robots_status: Optional[str] = None
    rate_limit_per_minute: Optional[int] = None
    enabled: bool
    metadata_json: Optional[dict] = None
    created_at: datetime
    updated_at: datetime


class SourceTestResult(BaseModel):
    """Result of a connectivity test against a source."""

    model_config = ConfigDict(from_attributes=True)

    source_id: str
    accessible: bool
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    latency_ms: Optional[int] = None
    error: Optional[str] = None
    enabled: bool
