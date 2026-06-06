"""Policy comparison schemas – diff and comparison results."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Request ──────────────────────────────────────────────────────────────

class ComparisonRequest(BaseModel):
    """Payload for comparing two policies."""

    model_config = ConfigDict(populate_by_name=True)

    left_policy_id: str
    right_policy_id: str
    left_version_id: str | None = None
    right_version_id: str | None = None
    comparison_type: str = "manual"


# ── Diff section ─────────────────────────────────────────────────────────

class DiffSection(BaseModel):
    """A single section diff between two policy versions."""

    model_config = ConfigDict(populate_by_name=True)

    section_title: str | None = None
    change_type: str  # added, removed, modified, unchanged
    left_content: str | None = None
    right_content: str | None = None


# ── Response ─────────────────────────────────────────────────────────────

class ComparisonResponse(BaseModel):
    """Policy comparison result returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    comparison_id: str
    left_policy_id: str
    right_policy_id: str
    comparison_type: str
    metadata_changes: list[dict] = Field(default_factory=list)
    added_sections: list[str] = Field(default_factory=list)
    removed_sections: list[str] = Field(default_factory=list)
    modified_sections: list[DiffSection] = Field(default_factory=list)
    classification_changes: list[dict] = Field(default_factory=list)
    summary: list[str] = Field(default_factory=list)
    created_at: datetime
