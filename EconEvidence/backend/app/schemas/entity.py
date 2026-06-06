"""Entity schemas – entities and mentions."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedResponse


# ── Entity ────────────────────────────────────────────────────────────────

class EntityResponse(BaseModel):
    """Entity representation with aggregated counts."""

    model_config = ConfigDict(from_attributes=True)

    entity_id: str
    canonical_name: str
    entity_type: str
    language: str = "zh"
    description: Optional[str] = None
    external_ids_json: Optional[dict] = None
    aliases_json: Optional[dict] = None
    normalized_name: str
    created_at: datetime
    updated_at: datetime
    metadata_json: Optional[dict] = None

    # ── Aggregated counts ──
    mention_count: int = Field(default=0, description="提及次数")
    document_count: int = Field(default=0, description="关联文档数")


class EntityListResponse(PaginatedResponse[EntityResponse]):
    """Paginated entity list."""

    pass


# ── Entity Mention ────────────────────────────────────────────────────────

class EntityMentionResponse(BaseModel):
    """Entity mention representation with entity info."""

    model_config = ConfigDict(from_attributes=True)

    mention_id: str
    entity_id: str
    document_id: str
    version_id: Optional[str] = None
    section_id: Optional[str] = None
    chunk_id: Optional[str] = None
    evidence_id: Optional[str] = None
    mention_text: str
    normalized_text: Optional[str] = None
    char_start: Optional[int] = None
    char_end: Optional[int] = None
    page_number: Optional[int] = None
    confidence: float = 1.0
    extraction_method: str = "dictionary"
    created_at: datetime
    metadata_json: Optional[dict] = None

    # ── Entity info (joined) ──
    canonical_name: Optional[str] = Field(default=None, description="实体标准名称")
    entity_type: Optional[str] = Field(default=None, description="实体类型")


class EntityMentionListResponse(PaginatedResponse[EntityMentionResponse]):
    """Paginated entity mention list."""

    pass
