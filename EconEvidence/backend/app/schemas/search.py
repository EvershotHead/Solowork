"""Search schemas – requests, results, suggestions."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Search mode ───────────────────────────────────────────────────────────

class SearchMode(str, Enum):
    """Available search modes."""

    keyword = "keyword"
    semantic = "semantic"
    hybrid = "hybrid"


# ── Request ───────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    """Payload for a search query."""

    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(description="搜索查询文本")
    mode: SearchMode = Field(default=SearchMode.hybrid, description="搜索模式")
    document_types: Optional[list[str]] = Field(default=None, description="文档类型过滤")
    source_ids: Optional[list[str]] = Field(default=None, description="数据源ID过滤")
    entity_types: Optional[list[str]] = Field(default=None, description="实体类型过滤")
    date_from: Optional[date] = Field(default=None, description="起始日期")
    date_to: Optional[date] = Field(default=None, description="截止日期")
    top_k: int = Field(default=20, ge=1, le=100, description="返回结果数")


# ── Result entities ───────────────────────────────────────────────────────

class SearchResultEntity(BaseModel):
    """Entity associated with a search result item."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: str
    name: str
    type: str


class SearchResultItem(BaseModel):
    """Single search result item."""

    model_config = ConfigDict(from_attributes=True)

    document_id: str
    version_id: Optional[str] = None
    chunk_id: Optional[str] = None
    evidence_id: Optional[str] = None
    title: str
    document_type: str
    source_name: Optional[str] = None
    publish_date: Optional[date] = None
    score: float
    snippet: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    source_url: Optional[str] = None
    entities: list[SearchResultEntity] = Field(default_factory=list)


# ── Response ──────────────────────────────────────────────────────────────

class SearchResponse(BaseModel):
    """Search results response."""

    model_config = ConfigDict(from_attributes=True)

    query: str
    mode: str
    total: int
    results: list[SearchResultItem]
    warnings: list[str] = Field(default_factory=list)


class SearchSuggestion(BaseModel):
    """Search suggestion / auto-complete entry."""

    model_config = ConfigDict(from_attributes=True)

    query: str
    count: int
