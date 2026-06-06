"""Policy classification schemas – taxonomy and classification results."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


# ── Taxonomy ─────────────────────────────────────────────────────────────

class TaxonomyNode(BaseModel):
    """A single node in a classification taxonomy."""

    model_config = ConfigDict(populate_by_name=True)

    code: str
    label: str
    description: str | None = None
    keywords: list[str] = Field(default_factory=list)
    parent_code: str | None = None


class TaxonomyResponse(BaseModel):
    """Full taxonomy with all nodes."""

    model_config = ConfigDict(from_attributes=True)

    taxonomy_type: str
    version: str
    nodes: list[TaxonomyNode]


# ── Classification result ────────────────────────────────────────────────

class ClassificationResult(BaseModel):
    """Result of classifying a policy against a taxonomy."""

    model_config = ConfigDict(populate_by_name=True)

    classification_type: str
    classification_code: str
    classification_label: str
    confidence: float
    score: float
    matched_keywords: list[str] = Field(default_factory=list)
    matched_sentences: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
