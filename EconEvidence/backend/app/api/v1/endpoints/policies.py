"""Policy endpoints – dashboard, CRUD, extraction, review, timeline, comparison, taxonomy, and export."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import DocumentNotFoundError, ValidationError
from app.schemas.policy import (
    PolicyDashboardResponse,
    PolicyDetailResponse,
    PolicyExtractRequest,
    PolicyListResponse,
    PolicyProfileResponse,
    PolicyReviewRequest,
    PolicyTimelineResponse,
)
from app.schemas.policy_classification import TaxonomyNode, TaxonomyResponse
from app.schemas.policy_comparison import ComparisonRequest, ComparisonResponse
from app.schemas.policy_export import PolicyExportRequest, PolicyExportResponse
from app.services.policy.extraction.classification_service import PolicyClassificationService
from app.services.policy.policy_service import PolicyService

router = APIRouter()


# ── Dashboard ─────────────────────────────────────────────────────────────


@router.get("/dashboard", response_model=PolicyDashboardResponse)
async def get_policy_dashboard(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyDashboardResponse:
    """Get policy dashboard with summary statistics and distributions."""
    service = PolicyService(session=db, settings=settings)
    data = service.get_dashboard()
    return PolicyDashboardResponse.model_validate(data)


# ── List / Search ─────────────────────────────────────────────────────────


@router.get("", response_model=PolicyListResponse)
async def list_policies(
    query: str | None = None,
    issuer_id: str | None = None,
    document_type: str | None = None,
    legal_level: str | None = None,
    validity_status: str | None = None,
    orientation: str | None = None,
    topic_codes: str | None = None,
    tool_codes: str | None = None,
    industry_codes: str | None = None,
    region_codes: str | None = None,
    publish_date_from: date | None = None,
    publish_date_to: date | None = None,
    manual_review_status: str | None = None,
    source_id: str | None = None,
    is_sample: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = "publish_date",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyListResponse:
    """List policies with filters and pagination.

    Comma-separated code parameters (topic_codes, tool_codes, etc.) are
    split into lists before being passed to the service layer.
    """
    service = PolicyService(session=db, settings=settings)

    filters: dict = {
        "query": query,
        "issuer_id": issuer_id,
        "document_type": document_type,
        "legal_level": legal_level,
        "validity_status": validity_status,
        "orientation": orientation,
        "topic_codes": topic_codes.split(",") if topic_codes else [],
        "tool_codes": tool_codes.split(",") if tool_codes else [],
        "industry_codes": industry_codes.split(",") if industry_codes else [],
        "region_codes": region_codes.split(",") if region_codes else [],
        "publish_date_from": publish_date_from,
        "publish_date_to": publish_date_to,
        "manual_review_status": manual_review_status,
        "source_id": source_id,
        "is_sample": is_sample,
        "page": page,
        "page_size": page_size,
        "sort_by": sort_by,
        "sort_order": sort_order,
    }

    items, total = service.list_policies(**filters)
    return PolicyListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[PolicyProfileResponse.model_validate(p) for p in items],
    )


# ── Timeline ──────────────────────────────────────────────────────────────


@router.get("/timeline", response_model=PolicyTimelineResponse)
async def get_policy_timeline(
    date_from: date | None = None,
    date_to: date | None = None,
    issuer_id: str | None = None,
    topic: str | None = None,
    industry: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyTimelineResponse:
    """Get policy timeline events with optional filters."""
    service = PolicyService(session=db, settings=settings)
    result = service.get_timeline(
        date_from=date_from,
        date_to=date_to,
        issuer_id=issuer_id,
        topic=topic,
        industry=industry,
        page=page,
        page_size=page_size,
    )
    return PolicyTimelineResponse.model_validate(result)


# ── Taxonomies ────────────────────────────────────────────────────────────


@router.get("/taxonomies")
async def list_taxonomies(
    db: Session = Depends(get_db),
) -> list[dict]:
    """List all available taxonomy types."""
    return [
        {"taxonomy_type": "topics", "label": "政策主题"},
        {"taxonomy_type": "tools", "label": "政策工具"},
        {"taxonomy_type": "targets", "label": "政策目标"},
        {"taxonomy_type": "industries", "label": "行业分类"},
        {"taxonomy_type": "regions", "label": "地区分类"},
    ]


@router.get("/taxonomies/topics", response_model=TaxonomyResponse)
async def get_topic_taxonomy() -> TaxonomyResponse:
    """Get the topic taxonomy with all nodes."""
    svc = PolicyClassificationService()
    nodes_raw = svc._load_taxonomy("topic")
    nodes = [
        TaxonomyNode(
            code=n["code"],
            label=n["label"],
            description=n.get("description"),
            keywords=n.get("keywords", []),
            parent_code=n.get("parent_code"),
        )
        for n in nodes_raw
    ]
    return TaxonomyResponse(taxonomy_type="topics", version="1.0.0", nodes=nodes)


@router.get("/taxonomies/tools", response_model=TaxonomyResponse)
async def get_tool_taxonomy() -> TaxonomyResponse:
    """Get the tool taxonomy with all nodes."""
    svc = PolicyClassificationService()
    nodes_raw = svc._load_taxonomy("tool")
    nodes = [
        TaxonomyNode(
            code=n["code"],
            label=n["label"],
            description=n.get("description"),
            keywords=n.get("keywords", []),
            parent_code=n.get("parent_code"),
        )
        for n in nodes_raw
    ]
    return TaxonomyResponse(taxonomy_type="tools", version="1.0.0", nodes=nodes)


@router.get("/taxonomies/targets", response_model=TaxonomyResponse)
async def get_target_taxonomy() -> TaxonomyResponse:
    """Get the target taxonomy with all nodes."""
    svc = PolicyClassificationService()
    nodes_raw = svc._load_taxonomy("target")
    nodes = [
        TaxonomyNode(
            code=n["code"],
            label=n["label"],
            description=n.get("description"),
            keywords=n.get("keywords", []),
            parent_code=n.get("parent_code"),
        )
        for n in nodes_raw
    ]
    return TaxonomyResponse(taxonomy_type="targets", version="1.0.0", nodes=nodes)


@router.get("/taxonomies/industries", response_model=TaxonomyResponse)
async def get_industry_taxonomy() -> TaxonomyResponse:
    """Get the industry taxonomy with all nodes."""
    svc = PolicyClassificationService()
    nodes_raw = svc._load_taxonomy("industry")
    nodes = [
        TaxonomyNode(
            code=n["code"],
            label=n["label"],
            description=n.get("description"),
            keywords=n.get("keywords", []),
            parent_code=n.get("parent_code"),
        )
        for n in nodes_raw
    ]
    return TaxonomyResponse(taxonomy_type="industries", version="1.0.0", nodes=nodes)


@router.get("/taxonomies/regions", response_model=TaxonomyResponse)
async def get_region_taxonomy() -> TaxonomyResponse:
    """Get the region taxonomy with all nodes."""
    svc = PolicyClassificationService()
    nodes_raw = svc._load_taxonomy("region")
    nodes = [
        TaxonomyNode(
            code=n["code"],
            label=n["label"],
            description=n.get("description"),
            keywords=n.get("keywords", []),
            parent_code=n.get("parent_code"),
        )
        for n in nodes_raw
    ]
    return TaxonomyResponse(taxonomy_type="regions", version="1.0.0", nodes=nodes)


# ── Detail ────────────────────────────────────────────────────────────────


@router.get("/{policy_id}", response_model=PolicyDetailResponse)
async def get_policy_detail(
    policy_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyDetailResponse:
    """Get full policy detail with issuers, classifications, relations, intensity, and attachments."""
    service = PolicyService(session=db, settings=settings)
    try:
        data = service.get_policy_detail(policy_id)
    except ValueError:
        raise DocumentNotFoundError(
            message=f"Policy '{policy_id}' not found",
            details={"policy_id": policy_id},
        )
    return PolicyDetailResponse.model_validate(data)


# ── Extraction ────────────────────────────────────────────────────────────


@router.post("/{policy_id}/extract")
async def extract_policy_metadata(
    policy_id: str,
    request: PolicyExtractRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Re-extract policy metadata using specified extractors.

    Runs the extraction pipeline on a policy and returns results with
    any warnings from individual extractors.
    """
    service = PolicyService(session=db, settings=settings)
    try:
        result = service.extract_policy_metadata(
            policy_id=policy_id,
            force=request.force,
            extractors=request.extractors,
        )
    except ValueError:
        raise DocumentNotFoundError(
            message=f"Policy '{policy_id}' not found",
            details={"policy_id": policy_id},
        )
    db.commit()
    return result


# ── Review ────────────────────────────────────────────────────────────────


@router.patch("/{policy_id}/review", response_model=PolicyProfileResponse)
async def review_policy(
    policy_id: str,
    request: PolicyReviewRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyProfileResponse:
    """Apply manual review to a policy.

    Override fields and confirm/reject/add classifications.
    """
    service = PolicyService(session=db, settings=settings)
    try:
        profile = service.review_policy(
            policy_id=policy_id,
            review_data=request.model_dump(exclude_unset=True),
        )
    except ValueError:
        raise DocumentNotFoundError(
            message=f"Policy '{policy_id}' not found",
            details={"policy_id": policy_id},
        )
    db.commit()
    return PolicyProfileResponse.model_validate(profile)


# ── Comparison ────────────────────────────────────────────────────────────


@router.post("/compare", response_model=ComparisonResponse)
async def compare_policies(
    request: ComparisonRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ComparisonResponse:
    """Compare two policies and return the diff result.

    Both policies must exist. The comparison is persisted as a
    Comparison record.
    """
    service = PolicyService(session=db, settings=settings)
    try:
        result = service.compare_policies(
            left_policy_id=request.left_policy_id,
            right_policy_id=request.right_policy_id,
            left_version_id=request.left_version_id,
            right_version_id=request.right_version_id,
            comparison_type=request.comparison_type,
        )
    except ValueError as exc:
        raise ValidationError(
            message=str(exc),
            details={
                "left_policy_id": request.left_policy_id,
                "right_policy_id": request.right_policy_id,
            },
        )
    db.commit()
    return ComparisonResponse.model_validate(result)


# ── Export ────────────────────────────────────────────────────────────────


@router.post("/export", response_model=PolicyExportResponse)
async def export_policies(
    request: PolicyExportRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PolicyExportResponse:
    """Export policies in the requested format with optional filters.

    Returns a download URL and metadata about the export.
    """
    service = PolicyService(session=db, settings=settings)
    result = service.export_policies(
        format=request.format,
        filters=request.filters,
        include_evidence=request.include_evidence,
    )
    db.commit()
    return PolicyExportResponse.model_validate(result)
