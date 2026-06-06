"""Document schemas – documents, versions, sections, chunks."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


# ── Create ────────────────────────────────────────────────────────────────

class DocumentCreate(BaseModel):
    """Payload for creating a new document."""

    model_config = ConfigDict(populate_by_name=True)

    source_id: Optional[str] = Field(default=None, description="所属数据源ID")
    canonical_title: str = Field(description="文档标准标题")
    document_type: str = Field(description="文档类型，如 policy, report, paper")
    language: Optional[str] = Field(default=None, description="语言代码，默认 zh")
    issuer: Optional[str] = Field(default=None, description="发布机构")
    authors_json: Optional[dict] = Field(default=None, description="作者列表(JSON)")
    publish_date: Optional[date] = Field(default=None, description="发布日期")
    effective_date: Optional[date] = Field(default=None, description="生效日期")
    expiry_date: Optional[date] = Field(default=None, description="失效日期")
    document_number: Optional[str] = Field(default=None, description="文号")
    source_url: Optional[str] = Field(default=None, description="原始来源URL")
    canonical_url: Optional[str] = Field(default=None, description="标准URL")
    access_policy: Optional[str] = Field(default=None, description="访问策略，默认 public")
    is_sample: Optional[bool] = Field(default=None, description="是否为样本数据")


# ── Responses ─────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    """Document representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    document_id: str
    source_id: Optional[str] = None
    canonical_title: str
    document_type: str
    language: str = "zh"
    issuer: Optional[str] = None
    authors_json: Optional[dict] = None
    publish_date: Optional[date] = None
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None
    document_number: Optional[str] = None
    source_url: Optional[str] = None
    canonical_url: Optional[str] = None
    access_policy: str = "public"
    content_status: str = "metadata_only"
    processing_status: str = "pending"
    is_sample: bool = False
    is_deleted: bool = False
    created_at: datetime
    updated_at: datetime
    metadata_json: Optional[dict] = None
    source_name: Optional[str] = None


class DocumentListResponse(PaginatedResponse[DocumentResponse]):
    """Paginated document list."""

    pass


class DocumentVersionResponse(BaseModel):
    """Document version representation."""

    model_config = ConfigDict(from_attributes=True)

    version_id: str
    document_id: str
    version_number: int = 1
    content_hash: str
    file_hash: Optional[str] = None
    mime_type: Optional[str] = None
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    raw_text_path: Optional[str] = None
    parsed_json_path: Optional[str] = None
    source_url: Optional[str] = None
    retrieved_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    parser_name: Optional[str] = None
    parser_version: Optional[str] = None
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    character_count: Optional[int] = None
    is_current: bool = True
    created_at: datetime
    metadata_json: Optional[dict] = None


class DocumentSectionResponse(BaseModel):
    """Document section representation."""

    model_config = ConfigDict(from_attributes=True)

    section_id: str
    document_id: str
    version_id: str
    parent_section_id: Optional[str] = None
    title: Optional[str] = None
    section_type: str = "unknown"
    level: int = 0
    order_index: int = 0
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    text_content: Optional[str] = None
    content_hash: Optional[str] = None
    metadata_json: Optional[dict] = None


class DocumentChunkResponse(BaseModel):
    """Document chunk representation (embedding_json excluded by default)."""

    model_config = ConfigDict(from_attributes=True)

    chunk_id: str
    document_id: str
    version_id: str
    section_id: Optional[str] = None
    chunk_index: int
    text_content: str
    token_estimate: Optional[int] = None
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    content_hash: Optional[str] = None
    created_at: datetime
    metadata_json: Optional[dict] = None


class DocumentDetailResponse(DocumentResponse):
    """Extended document response with versions, sections, and current version."""

    versions: list[DocumentVersionResponse] = Field(default_factory=list)
    sections: list[DocumentSectionResponse] = Field(default_factory=list)
    current_version: Optional[DocumentVersionResponse] = None
