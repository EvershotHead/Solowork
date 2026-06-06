"""Evidence schemas – evidence spans, citations."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


# ── Create / Update ───────────────────────────────────────────────────────

class EvidenceCreate(BaseModel):
    """Payload for creating a new evidence span."""

    model_config = ConfigDict(populate_by_name=True)

    document_id: str = Field(description="所属文档ID")
    version_id: Optional[str] = Field(default=None, description="所属版本ID")
    section_id: Optional[str] = Field(default=None, description="所属章节ID")
    chunk_id: Optional[str] = Field(default=None, description="所属分块ID")
    page_number: Optional[int] = Field(default=None, description="页码")
    page_start: Optional[int] = Field(default=None, description="起始页")
    page_end: Optional[int] = Field(default=None, description="结束页")
    char_start: Optional[int] = Field(default=None, description="起始字符位置")
    char_end: Optional[int] = Field(default=None, description="结束字符位置")
    quoted_text: str = Field(description="引用原文")
    context_before: Optional[str] = Field(default=None, description="上文上下文")
    context_after: Optional[str] = Field(default=None, description="下文上下文")
    evidence_type: Optional[str] = Field(default=None, description="证据类型")
    extraction_method: Optional[str] = Field(default=None, description="提取方法")
    confidence: Optional[float] = Field(default=None, description="置信度 0-1")
    verified: Optional[bool] = Field(default=None, description="是否已验证")
    created_by: Optional[str] = Field(default=None, description="创建者")
    metadata_json: Optional[dict] = Field(default=None, description="附加元数据")


class EvidenceUpdate(BaseModel):
    """Payload for partially updating an evidence span."""

    model_config = ConfigDict(populate_by_name=True)

    verified: Optional[bool] = None
    metadata_json: Optional[dict] = None


# ── Responses ─────────────────────────────────────────────────────────────

class EvidenceResponse(BaseModel):
    """Full evidence span representation with document, location, and provenance info."""

    model_config = ConfigDict(from_attributes=True)

    # ── Identity ──
    evidence_id: str

    # ── Core fields ──
    document_id: str
    version_id: Optional[str] = None
    section_id: Optional[str] = None
    chunk_id: Optional[str] = None
    page_number: Optional[int] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    quoted_text: str
    context_before: Optional[str] = None
    context_after: Optional[str] = None
    evidence_type: str = "other"
    extraction_method: str = "parser"
    confidence: float = 1.0
    verified: bool = False
    created_by: Optional[str] = None
    created_at: datetime
    metadata_json: Optional[dict] = None

    # ── Document info (joined) ──
    title: Optional[str] = Field(default=None, description="文档标题")
    source_url: Optional[str] = Field(default=None, description="文档来源URL")

    # ── Location info (joined) ──
    section_title: Optional[str] = Field(default=None, description="章节标题")


class EvidenceListResponse(PaginatedResponse[EvidenceResponse]):
    """Paginated evidence list."""

    pass


# ── Citation ──────────────────────────────────────────────────────────────

class CitationFormat(BaseModel):
    """Citation representation for an evidence span."""

    model_config = ConfigDict(from_attributes=True)

    document_title: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    quoted_text: str
    source_url: Optional[str] = None
