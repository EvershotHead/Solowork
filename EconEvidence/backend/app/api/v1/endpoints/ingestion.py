"""Ingestion endpoints – file upload, URL import, sample import, job status."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import (
    FileTooLargeError,
    IngestionFailedError,
    UnsupportedFileTypeError,
)
from app.repositories.ingestion_repository import IngestionRepository
from app.schemas.ingestion import (
    FileUploadResponse,
    IngestionJobListResponse,
    IngestionJobResponse,
    SampleImportRequest,
    SampleImportResponse,
    UrlImportRequest,
    UrlImportResponse,
)
from app.services.ingestion.pipeline import IngestionPipeline

router = APIRouter()


@router.post("/files", response_model=FileUploadResponse, status_code=201)
async def upload_file(
    file: UploadFile,
    source_id: str | None = None,
    document_type: str | None = None,
    title: str | None = None,
    access_policy: str = "public",
    tags: str | None = None,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> FileUploadResponse:
    """Upload a file for ingestion.

    Accepts multipart/form-data with file and optional metadata fields.
    """
    # Validate file size
    max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise FileTooLargeError(
            message=f"File size ({len(content)} bytes) exceeds maximum ({max_size} bytes)",
            details={"max_size_mb": settings.MAX_UPLOAD_SIZE_MB},
        )

    # Validate file extension
    if file.filename:
        suffix = Path(file.filename).suffix.lower()
        if suffix not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise UnsupportedFileTypeError(
                message=f"File type '{suffix}' is not allowed",
                details={
                    "extension": suffix,
                    "allowed": settings.ALLOWED_UPLOAD_EXTENSIONS,
                },
            )

    # Save uploaded file to temp location
    tmp_dir = Path(settings.STORAGE_ROOT) / "temp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        dir=str(tmp_dir),
        suffix=Path(file.filename or "upload").suffix,
        delete=False,
    ) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    # Parse tags
    tag_list = tags.split(",") if tags else None

    # Run ingestion pipeline
    pipeline = IngestionPipeline(settings=settings, session=db)
    result = pipeline.ingest_file(
        file_path=tmp_path,
        original_filename=file.filename or "upload",
        source_id=source_id,
        document_type=document_type,
        title=title,
        access_policy=access_policy,
        tags=tag_list,
    )

    if "error" in result:
        raise IngestionFailedError(
            message=result["error"],
            details=result,
        )

    db.commit()

    # Find the job that was created for this ingestion
    job_id = result.get("job_id", "")

    return FileUploadResponse(
        job_id=job_id,
        status="processing",
        file_name=file.filename or "upload",
    )


@router.post("/url", response_model=UrlImportResponse, status_code=201)
async def import_url(
    payload: UrlImportRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> UrlImportResponse:
    """Import a document from a URL."""
    pipeline = IngestionPipeline(settings=settings, session=db)
    result = pipeline.ingest_url(
        url=payload.url,
        source_id=payload.source_id,
        document_type=payload.document_type,
        access_policy=payload.access_policy,
        respect_robots=payload.respect_robots,
    )

    if "error" in result:
        raise IngestionFailedError(
            message=result["error"],
            details=result,
        )

    db.commit()

    job_id = result.get("job_id", "")

    return UrlImportResponse(
        job_id=job_id,
        status="processing",
        url=payload.url,
    )


@router.post("/samples", response_model=SampleImportResponse, status_code=201)
async def import_samples(
    payload: SampleImportRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> SampleImportResponse:
    """Import sample data into the system."""
    pipeline = IngestionPipeline(settings=settings, session=db)
    result = pipeline.ingest_sample(sample_type=payload.sample_type.value)

    if "error" in result:
        raise IngestionFailedError(
            message=result["error"],
            details=result,
        )

    db.commit()

    # Collect job IDs from results
    job_ids: list[str] = []
    if "results" in result:
        # 'all' sample type returns multiple results
        for r in result["results"]:
            if "job_id" in r:
                job_ids.append(r["job_id"])
    elif "job_id" in result:
        job_ids.append(result["job_id"])

    return SampleImportResponse(
        job_ids=job_ids,
        status="processing",
    )


@router.get("/jobs", response_model=IngestionJobListResponse)
async def list_jobs(
    status: str | None = None,
    source_id: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
) -> IngestionJobListResponse:
    """List ingestion jobs with optional filters."""
    repo = IngestionRepository(session=db)
    offset = (page - 1) * page_size
    items, total = repo.list_jobs(
        status=status,
        source_id=source_id,
        offset=offset,
        limit=page_size,
    )
    return IngestionJobListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[IngestionJobResponse.model_validate(j) for j in items],
    )


@router.get("/jobs/{job_id}", response_model=IngestionJobResponse)
async def get_job(
    job_id: str,
    db: Session = Depends(get_db),
) -> IngestionJobResponse:
    """Get ingestion job status by ID."""
    repo = IngestionRepository(session=db)
    job = repo.get_by_job_id(job_id)
    if job is None:
        from app.core.exceptions import ValidationError

        raise ValidationError(
            message=f"Ingestion job '{job_id}' not found",
            details={"job_id": job_id},
        )
    return IngestionJobResponse.model_validate(job)
