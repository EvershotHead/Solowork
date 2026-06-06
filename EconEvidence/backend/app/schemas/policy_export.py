"""Policy export schemas – export request and response."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Request ──────────────────────────────────────────────────────────────

class PolicyExportRequest(BaseModel):
    """Payload for exporting policies."""

    model_config = ConfigDict(populate_by_name=True)

    format: str = "json"  # json or csv
    filters: dict = Field(default_factory=dict)
    include_evidence: bool = False


# ── Response ─────────────────────────────────────────────────────────────

class PolicyExportResponse(BaseModel):
    """Export result with download URL and metadata."""

    model_config = ConfigDict(from_attributes=True)

    download_url: str | None = None
    format: str
    record_count: int
    generated_at: datetime
    taxonomy_version: str
    extractor_version: str
