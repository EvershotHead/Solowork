"""UrlIngestor – handles URL import ingestion end-to-end."""

from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import DownloadFailedError
from app.core.ids import (
    CHUNK_PREFIX,
    DOCUMENT_PREFIX,
    EVIDENCE_PREFIX,
    PROVENANCE_PREFIX,
    SECTION_PREFIX,
    VERSION_PREFIX,
    generate_id,
)
from app.core.security import (
    compute_content_hash,
    compute_file_hash,
    is_url_allowed,
    sanitize_filename,
)
from app.models.evidence import DocumentChunk, DocumentSection, EvidenceSpan
from app.repositories.document_repository import DocumentRepository
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.ingestion_repository import IngestionRepository
from app.services.chunking import SectionSplitter, TextChunker
from app.services.ingestion.deduplicator import Deduplicator
from app.services.ingestion.storage import StorageService
from app.services.ingestion.version_service import VersionService
from app.services.parsers import get_parser
from app.services.parsers.base import ParsedDocument

logger = logging.getLogger(__name__)

# Allowed content types for URL import.
_ALLOWED_CONTENT_TYPES: set[str] = {
    "text/html",
    "application/xhtml+xml",
    "application/pdf",
}

# Mapping from content-type to file extension.
_CONTENT_TYPE_TO_EXT: dict[str, str] = {
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "application/pdf": ".pdf",
}


class UrlIngestor:
    """Import documents from URLs with SSRF protection."""

    def __init__(
        self,
        storage: StorageService,
        document_repo: DocumentRepository,
        ingestion_repo: IngestionRepository,
        evidence_repo: EvidenceRepository,
        deduplicator: Deduplicator,
        version_service: VersionService,
        settings: Settings,
    ) -> None:
        self.storage = storage
        self.document_repo = document_repo
        self.ingestion_repo = ingestion_repo
        self.evidence_repo = evidence_repo
        self.deduplicator = deduplicator
        self.version_service = version_service
        self.settings = settings
        self.section_splitter = SectionSplitter()
        self.text_chunker = TextChunker()

    def ingest_url(
        self,
        url: str,
        source_id: str | None,
        document_type: str | None,
        access_policy: str,
        respect_robots: bool,
        job_id: str,
        session: Session,
    ) -> dict:
        """URL import flow.

        Steps:
        1.  Validate URL (http/https only, no SSRF)
        2.  Download content with httpx
        3.  Check Content-Type
        4.  Check response size
        5.  Save content to temp file
        6.  Parse using appropriate parser (HTML or PDF)
        7.  Create Document, Version, Sections, Chunks, Evidence, Provenance
        8.  Update job status
        9.  Return result

        Security:
        - Block localhost, private IPs, file:// etc.
        - Set timeout from settings
        - Set User-Agent from settings
        - Limit max response size
        - Only allow HTML and PDF content types
        """
        warnings: list[str] = []

        try:
            # ── 1. Validate URL ────────────────────────────────────────────
            self._update_progress(job_id, "validating_url", 0.05)
            is_url_allowed(url)  # raises UrlNotAllowedError or SSRFBlockedError

            # ── 2. Download content ────────────────────────────────────────
            self._update_progress(job_id, "downloading", 0.10)
            content_bytes, content_type = self._download(url)

            # ── 3. Check Content-Type ──────────────────────────────────────
            self._update_progress(job_id, "checking_content_type", 0.15)
            # Normalize content-type (strip charset etc.)
            ct_base = content_type.split(";")[0].strip().lower()
            if ct_base not in _ALLOWED_CONTENT_TYPES:
                raise DownloadFailedError(
                    message=f"Unsupported Content-Type '{ct_base}'. "
                    f"Allowed: {sorted(_ALLOWED_CONTENT_TYPES)}",
                    details={"url": url, "content_type": ct_base},
                )

            # ── 4. Check response size ─────────────────────────────────────
            self._update_progress(job_id, "checking_size", 0.20)
            max_bytes = self.settings.URL_IMPORT_MAX_SIZE_MB * 1024 * 1024
            if len(content_bytes) > max_bytes:
                raise DownloadFailedError(
                    message=f"Response size {len(content_bytes)} bytes exceeds "
                    f"limit of {max_bytes} bytes",
                    details={"url": url, "size": len(content_bytes)},
                )

            # ── 5. Save content to temp file ───────────────────────────────
            self._update_progress(job_id, "saving_temp", 0.25)
            ext = _CONTENT_TYPE_TO_EXT.get(ct_base, ".html")
            tmp_file = tempfile.NamedTemporaryFile(
                suffix=ext, delete=False, dir=str(self.storage.storage_root / "temp"),
            )
            try:
                tmp_file.write(content_bytes)
                tmp_file.close()
                file_path = Path(tmp_file.name)
            except Exception:
                tmp_file.close()
                raise

            # ── 6. Parse using appropriate parser ──────────────────────────
            self._update_progress(job_id, "parsing", 0.35)
            parser = get_parser(ext, mime_type=ct_base)
            if parser is None:
                raise DownloadFailedError(
                    message=f"No parser found for content type '{ct_base}'",
                    details={"url": url, "content_type": ct_base},
                )

            parsed: ParsedDocument = parser.parse(file_path)
            if parsed.warnings:
                warnings.extend(parsed.warnings)

            # ── 7. Create Document, Version, Sections, Chunks, Evidence,
            #       Provenance ──────────────────────────────────────────────
            self._update_progress(job_id, "computing_hashes", 0.40)
            file_hash = compute_file_hash(file_path)
            content_hash = compute_content_hash(parsed.text)

            # Create Document
            self._update_progress(job_id, "creating_document", 0.45)
            document_id = generate_id(DOCUMENT_PREFIX)
            document = self.document_repo.create(
                document_id=document_id,
                source_id=source_id or "src_url_import",
                canonical_title=parsed.title or url,
                document_type=document_type or "unknown",
                language=parsed.language or "zh",
                access_policy=access_policy,
                content_status="metadata_only",
                processing_status="pending",
                canonical_url=url,
                metadata_json={"import_url": url, "respect_robots": respect_robots},
            )

            # Create Version
            self._update_progress(job_id, "creating_version", 0.50)
            version_id = generate_id(VERSION_PREFIX)
            safe_filename = sanitize_filename(url.split("/")[-1] or "downloaded") + ext
            saved_path = self.storage.save_original(
                document.document_id, version_id, safe_filename, content_bytes
            )
            parsed_json_path = self.storage.save_parsed(
                document.document_id, version_id, parsed.model_dump_json()
            )
            raw_text_path = self.storage.save_text(
                document.document_id, version_id, parsed.text
            )

            version = self.version_service.create_new_version(
                document_id=document.document_id,
                content_hash=content_hash,
                file_hash=file_hash,
                mime_type=ct_base,
                file_name=safe_filename,
                file_path=str(saved_path),
                raw_text_path=str(raw_text_path),
                parsed_json_path=str(parsed_json_path),
                source_url=url,
                retrieved_at=datetime.now(timezone.utc),
                parser_name=parser.parser_name,
                parser_version=parser.parser_version,
                page_count=len(parsed.pages) or None,
                word_count=len(parsed.text.split()) if parsed.text else None,
                character_count=len(parsed.text) if parsed.text else None,
            )

            document.content_status = "full_text"
            document.processing_status = "processing"
            document.current_version_id = version.version_id
            session.flush()

            # Sections
            self._update_progress(job_id, "creating_sections", 0.60)
            section_records = self._create_sections(
                document.document_id, version.version_id, parsed
            )

            # Chunks
            self._update_progress(job_id, "creating_chunks", 0.70)
            chunk_records = self._create_chunks(
                document.document_id, version.version_id, parsed, section_records
            )

            # Evidence
            self._update_progress(job_id, "creating_evidence", 0.80)
            self._create_evidence_spans(
                document.document_id, version.version_id, chunk_records, section_records
            )

            # Provenance
            self._update_progress(job_id, "creating_provenance", 0.85)
            self.evidence_repo.create_provenance(
                provenance_id=generate_id(PROVENANCE_PREFIX),
                resource_type="document_version",
                resource_id=version.version_id,
                source_id=source_id,
                source_url=url,
                acquired_by="url_import",
                acquired_at=datetime.now(timezone.utc),
                parser_name=parser.parser_name,
                parser_version=parser.parser_version,
                input_hash=file_hash,
                output_hash=content_hash,
                parent_resource_id=document.document_id,
                operation="ingest_url",
                metadata_json={
                    "url": url,
                    "content_type": ct_base,
                    "content_size": len(content_bytes),
                    "section_count": len(section_records),
                    "chunk_count": len(chunk_records),
                },
            )

            # ── 8. Update job status ───────────────────────────────────────
            self._update_progress(job_id, "finalizing", 0.95)
            document.processing_status = "completed"
            session.flush()

            self.ingestion_repo.update_job_status(
                job_id,
                "completed",
                result_document_id=document.document_id,
                result_version_id=version.version_id,
                completed_at=datetime.now(timezone.utc),
                progress=1.0,
                current_step="completed",
                warnings_json={"warnings": warnings} if warnings else None,
            )
            session.commit()

            # ── 9. Return result ───────────────────────────────────────────
            return {
                "document_id": document.document_id,
                "version_id": version.version_id,
                "warnings": warnings,
                "section_count": len(section_records),
                "chunk_count": len(chunk_records),
            }

        except Exception as exc:
            logger.exception("URL ingestion failed for job %s", job_id)
            session.rollback()
            self._mark_job_failed(job_id, str(exc), session)
            return {
                "error": str(exc),
                "job_id": job_id,
                "warnings": warnings,
            }

    # ── Download ───────────────────────────────────────────────────────────

    def _download(self, url: str) -> tuple[bytes, str]:
        """Download URL content using httpx with security settings.

        Returns (content_bytes, content_type).
        Raises :class:`DownloadFailedError` on failure.
        """
        timeout = self.settings.URL_IMPORT_TIMEOUT_SECONDS
        user_agent = self.settings.URL_IMPORT_USER_AGENT
        max_size = self.settings.URL_IMPORT_MAX_SIZE_MB * 1024 * 1024

        try:
            with httpx.Client(
                timeout=timeout,
                follow_redirects=True,
                max_redirects=5,
                headers={"User-Agent": user_agent},
            ) as client:
                response = client.get(url)
                response.raise_for_status()

                content_type = response.headers.get("content-type", "application/octet-stream")
                content = response.content

                if len(content) > max_size:
                    raise DownloadFailedError(
                        message=f"Response exceeds {self.settings.URL_IMPORT_MAX_SIZE_MB} MB limit",
                        details={"url": url, "size": len(content)},
                    )

                return content, content_type

        except httpx.HTTPStatusError as exc:
            raise DownloadFailedError(
                message=f"HTTP {exc.response.status_code} for URL: {url}",
                details={"url": url, "status_code": exc.response.status_code},
            ) from exc
        except httpx.RequestError as exc:
            raise DownloadFailedError(
                message=f"Request failed for URL: {url} – {exc}",
                details={"url": url, "error": str(exc)},
            ) from exc

    # ── Section creation ───────────────────────────────────────────────────

    def _create_sections(
        self,
        document_id: str,
        version_id: str,
        parsed: ParsedDocument,
    ) -> list[DocumentSection]:
        """Extract sections from parsed document and persist them."""
        section_data_list = self.section_splitter.split(parsed)

        section_ids: list[str] = []
        records: list[DocumentSection] = []

        for sec_data in section_data_list:
            sec_id = generate_id(SECTION_PREFIX)
            section_ids.append(sec_id)

            parent_section_id: str | None = None
            if sec_data.parent_index is not None and sec_data.parent_index < len(section_ids):
                parent_section_id = section_ids[sec_data.parent_index]

            record = DocumentSection(
                section_id=sec_id,
                document_id=document_id,
                version_id=version_id,
                parent_section_id=parent_section_id,
                title=sec_data.title,
                section_type=sec_data.section_type,
                level=sec_data.level,
                order_index=sec_data.order_index,
                page_start=sec_data.page_start,
                page_end=sec_data.page_end,
                text_content=sec_data.text_content,
                content_hash=compute_content_hash(sec_data.text_content) if sec_data.text_content else None,
                metadata_json=sec_data.metadata or None,
            )
            self.document_repo.session.add(record)
            records.append(record)

        self.document_repo.session.flush()
        return records

    # ── Chunk creation ─────────────────────────────────────────────────────

    def _create_chunks(
        self,
        document_id: str,
        version_id: str,
        parsed: ParsedDocument,
        section_records: list[DocumentSection],
    ) -> list[DocumentChunk]:
        """Generate chunks from parsed document and persist them."""
        section_data_list = self.section_splitter.split(parsed)
        chunks_data = self.text_chunker.chunk_text(parsed.text, section_data_list)

        section_id_by_index: dict[int, str] = {}
        for rec in section_records:
            section_id_by_index[rec.order_index] = rec.section_id

        records: list[DocumentChunk] = []
        for chunk_data in chunks_data:
            section_id: str | None = None
            if chunk_data.section_index is not None:
                section_id = section_id_by_index.get(chunk_data.section_index)

            record = DocumentChunk(
                chunk_id=generate_id(CHUNK_PREFIX),
                document_id=document_id,
                version_id=version_id,
                section_id=section_id,
                chunk_index=chunk_data.chunk_index,
                text_content=chunk_data.text_content,
                token_estimate=chunk_data.token_estimate,
                page_start=chunk_data.page_start,
                page_end=chunk_data.page_end,
                char_start=chunk_data.char_start,
                char_end=chunk_data.char_end,
                content_hash=compute_content_hash(chunk_data.text_content),
                metadata_json=chunk_data.metadata or None,
            )
            self.document_repo.session.add(record)
            records.append(record)

        self.document_repo.session.flush()
        return records

    # ── Evidence span creation ─────────────────────────────────────────────

    def _create_evidence_spans(
        self,
        document_id: str,
        version_id: str,
        chunk_records: list[DocumentChunk],
        section_records: list[DocumentSection],
    ) -> list[EvidenceSpan]:
        """Create one EvidenceSpan per chunk."""
        section_map: dict[str | None, DocumentSection] = {}
        for sec in section_records:
            section_map[sec.section_id] = sec

        records: list[EvidenceSpan] = []
        for chunk in chunk_records:
            context_before: str | None = None
            context_after: str | None = None
            section = section_map.get(chunk.section_id)
            if section and section.text_content and chunk.text_content:
                sec_text = section.text_content
                idx = sec_text.find(chunk.text_content[:100])
                if idx >= 0:
                    context_before = sec_text[:idx][-200:] if idx > 0 else None
                    end = idx + len(chunk.text_content)
                    context_after = sec_text[end:][:200] if end < len(sec_text) else None

            record = EvidenceSpan(
                evidence_id=generate_id(EVIDENCE_PREFIX),
                document_id=document_id,
                version_id=version_id,
                section_id=chunk.section_id,
                chunk_id=chunk.chunk_id,
                page_number=chunk.page_start,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                char_start=chunk.char_start,
                char_end=chunk.char_end,
                quoted_text=chunk.text_content,
                context_before=context_before,
                context_after=context_after,
                evidence_type="text_segment",
                extraction_method="parser",
                confidence=1.0,
                verified=False,
                created_by="ingestion_pipeline",
            )
            self.evidence_repo.session.add(record)
            records.append(record)

        self.evidence_repo.session.flush()
        return records

    # ── Job helpers ────────────────────────────────────────────────────────

    def _update_progress(self, job_id: str, step: str, progress: float) -> None:
        """Update the ingestion job's current step and progress."""
        self.ingestion_repo.update_job_progress(job_id, step, progress)

    def _mark_job_failed(
        self, job_id: str, error_message: str, session: Session
    ) -> None:
        """Mark an ingestion job as failed."""
        try:
            self.ingestion_repo.update_job_status(
                job_id,
                "failed",
                error_message=error_message,
                completed_at=datetime.now(timezone.utc),
                current_step="failed",
            )
            session.commit()
        except Exception:
            logger.exception("Failed to mark job %s as failed", job_id)
            session.rollback()
