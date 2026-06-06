"""Document management endpoints – listing, detail, versions, sections, chunks, entities, delete, reprocess."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import DocumentNotFoundError
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DocumentChunkResponse,
    DocumentDetailResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentSectionResponse,
    DocumentVersionResponse,
)
from app.schemas.entity import EntityMentionListResponse, EntityMentionResponse
from app.services.ingestion.pipeline import IngestionPipeline

router = APIRouter()


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    document_type: str | None = None,
    source_id: str | None = None,
    processing_status: str | None = None,
    access_policy: str | None = None,
    language: str | None = None,
    is_sample: bool | None = None,
    query: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """List documents with filters and pagination."""
    repo = DocumentRepository(session=db)
    offset = (page - 1) * page_size
    items, total = repo.list_documents(
        document_type=document_type,
        source_id=source_id,
        processing_status=processing_status,
        access_policy=access_policy,
        language=language,
        is_sample=is_sample,
        query=query,
        offset=offset,
        limit=page_size,
    )
    return DocumentListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[DocumentResponse.model_validate(d) for d in items],
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db),
) -> DocumentDetailResponse:
    """Get document detail with versions, sections, and current version."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )

    versions = repo.get_versions(document_id)
    sections = repo.get_sections(document_id)

    current_version = None
    for v in versions:
        if v.is_current:
            current_version = v
            break

    return DocumentDetailResponse(
        document_id=document.document_id,
        source_id=document.source_id,
        canonical_title=document.canonical_title,
        document_type=document.document_type,
        language=document.language,
        issuer=document.issuer,
        authors_json=document.authors_json,
        publish_date=document.publish_date,
        effective_date=document.effective_date,
        expiry_date=document.expiry_date,
        document_number=document.document_number,
        source_url=document.source_url,
        canonical_url=document.canonical_url,
        access_policy=document.access_policy,
        content_status=document.content_status,
        processing_status=document.processing_status,
        is_sample=document.is_sample,
        is_deleted=document.is_deleted,
        created_at=document.created_at,
        updated_at=document.updated_at,
        metadata_json=document.metadata_json,
        source_name=None,
        versions=[DocumentVersionResponse.model_validate(v) for v in versions],
        sections=[DocumentSectionResponse.model_validate(s) for s in sections],
        current_version=(
            DocumentVersionResponse.model_validate(current_version)
            if current_version
            else None
        ),
    )


@router.get("/{document_id}/versions", response_model=list[DocumentVersionResponse])
async def list_versions(
    document_id: str,
    db: Session = Depends(get_db),
) -> list[DocumentVersionResponse]:
    """List all versions of a document."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )
    versions = repo.get_versions(document_id)
    return [DocumentVersionResponse.model_validate(v) for v in versions]


@router.get("/{document_id}/sections", response_model=list[DocumentSectionResponse])
async def list_sections(
    document_id: str,
    db: Session = Depends(get_db),
) -> list[DocumentSectionResponse]:
    """List all sections of a document."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )
    sections = repo.get_sections(document_id)
    return [DocumentSectionResponse.model_validate(s) for s in sections]


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkResponse])
async def list_chunks(
    document_id: str,
    db: Session = Depends(get_db),
) -> list[DocumentChunkResponse]:
    """List all chunks of a document."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )
    chunks = repo.get_chunks(document_id)
    return [DocumentChunkResponse.model_validate(c) for c in chunks]


@router.get("/{document_id}/entities", response_model=EntityMentionListResponse)
async def list_entity_mentions(
    document_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> EntityMentionListResponse:
    """List all entity mentions for a document."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )

    mentions = repo.get_entities(document_id)
    total = len(mentions)
    offset = (page - 1) * page_size
    paginated = mentions[offset : offset + page_size]

    return EntityMentionListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[EntityMentionResponse.model_validate(m) for m in paginated],
    )


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
) -> None:
    """Soft delete a document."""
    repo = DocumentRepository(session=db)
    deleted = repo.soft_delete(document_id)
    if not deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )
    db.commit()


@router.post("/{document_id}/reprocess", response_model=DocumentResponse)
async def reprocess_document(
    document_id: str,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Reprocess a document (re-parse and re-index)."""
    repo = DocumentRepository(session=db)
    document = repo.get_by_document_id(document_id)
    if document is None or document.is_deleted:
        raise DocumentNotFoundError(
            message=f"Document '{document_id}' not found",
            details={"document_id": document_id},
        )

    pipeline = IngestionPipeline(settings=settings, session=db)
    result = pipeline.reprocess_version(document_id)

    if "error" in result:
        from app.core.exceptions import IngestionFailedError

        raise IngestionFailedError(
            message=result["error"],
            details={"document_id": document_id},
        )

    db.commit()

    # Refresh the document after reprocessing
    document = repo.get_by_document_id(document_id)
    return DocumentResponse.model_validate(document)
