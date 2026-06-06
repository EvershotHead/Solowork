"""Evidence endpoints – CRUD for evidence spans."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.evidence import (
    EvidenceCreate,
    EvidenceResponse,
    EvidenceUpdate,
)
from app.services.evidence.evidence_service import EvidenceService

router = APIRouter()


@router.get("/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence(
    evidence_id: str,
    db: Session = Depends(get_db),
) -> EvidenceResponse:
    """Get evidence with full context (document info, location, provenance)."""
    service = EvidenceService(session=db)
    result = service.get_evidence(evidence_id)
    if result is None:
        from app.core.exceptions import DocumentNotFoundError

        raise DocumentNotFoundError(
            message=f"Evidence '{evidence_id}' not found",
            details={"evidence_id": evidence_id},
        )

    # Build response from the service result dict
    document_info = result.get("document") or {}
    location_info = result.get("location") or {}

    return EvidenceResponse(
        evidence_id=result["evidence_id"],
        document_id=result.get("document_id", ""),
        version_id=result.get("version_id"),
        section_id=result.get("section_id"),
        chunk_id=result.get("chunk_id"),
        page_number=location_info.get("page_number"),
        page_start=result.get("page_start"),
        page_end=result.get("page_end"),
        char_start=location_info.get("char_start"),
        char_end=location_info.get("char_end"),
        quoted_text=result["quoted_text"],
        context_before=result.get("context_before"),
        context_after=result.get("context_after"),
        evidence_type=result.get("evidence_type", "other"),
        extraction_method=result.get("extraction_method", "parser"),
        confidence=result.get("confidence", 1.0),
        verified=result.get("verified", False),
        created_by=result.get("created_by"),
        created_at=result.get("created_at", ""),
        metadata_json=result.get("metadata_json"),
        title=document_info.get("title"),
        source_url=document_info.get("source_url"),
        section_title=location_info.get("section_title"),
    )


@router.post("", response_model=EvidenceResponse, status_code=201)
async def create_evidence(
    payload: EvidenceCreate,
    db: Session = Depends(get_db),
) -> EvidenceResponse:
    """Create a new evidence span manually."""
    service = EvidenceService(session=db)
    evidence = service.create_evidence(**payload.model_dump())
    db.commit()
    return EvidenceResponse.model_validate(evidence)


@router.patch("/{evidence_id}", response_model=EvidenceResponse)
async def update_evidence(
    evidence_id: str,
    payload: EvidenceUpdate,
    db: Session = Depends(get_db),
) -> EvidenceResponse:
    """Update evidence (verified flag and metadata)."""
    service = EvidenceService(session=db)
    update_data = payload.model_dump(exclude_unset=True)
    evidence = service.update_evidence(evidence_id, **update_data)
    if evidence is None:
        from app.core.exceptions import DocumentNotFoundError

        raise DocumentNotFoundError(
            message=f"Evidence '{evidence_id}' not found",
            details={"evidence_id": evidence_id},
        )
    db.commit()
    return EvidenceResponse.model_validate(evidence)
