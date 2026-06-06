"""FileIngestor – handles file upload ingestion end-to-end."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings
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
    validate_file_extension,
    validate_file_size,
)
from app.models.document import Document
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


class FileIngestor:
    """Complete file ingestion pipeline: validate → store → parse → chunk → record."""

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

    def ingest_file(
        self,
        file_path: Path,
        original_filename: str,
        source_id: str | None,
        document_type: str | None,
        title: str | None,
        access_policy: str,
        tags: list[str] | None,
        job_id: str,
        session: Session,
    ) -> dict:
        """Complete file ingestion flow.

        Steps:
        1.  Validate file extension and size
        2.  Compute file hash
        3.  Check for file duplicates
        4.  Save original file via StorageService
        5.  Parse document using appropriate parser
        6.  Compute content hash
        7.  Create or find Document
        8.  Create DocumentVersion
        9.  Extract sections using SectionSplitter
        10. Create DocumentSection records
        11. Generate chunks using TextChunker
        12. Create DocumentChunk records
        13. Create EvidenceSpan for each chunk
        14. Create ProvenanceRecord
        15. Update IngestionJob status
        16. Return result dict with document_id, version_id, warnings

        On failure the job status is set to ``failed`` and a result dict with
        error information is returned (no exception is raised).
        """
        warnings: list[str] = []

        try:
            # ── 1. Validate file extension and size ────────────────────────
            self._update_progress(job_id, "validating", 0.05)
            ext = validate_file_extension(
                original_filename, self.settings.ALLOWED_UPLOAD_EXTENSIONS
            )
            file_size = file_path.stat().st_size
            validate_file_size(file_size, self.settings.MAX_UPLOAD_SIZE_MB)

            # ── 2. Compute file hash ───────────────────────────────────────
            self._update_progress(job_id, "hashing", 0.10)
            file_hash = compute_file_hash(file_path)

            # ── 3. Check for file duplicates ───────────────────────────────
            self._update_progress(job_id, "checking_duplicates", 0.15)
            existing_version = self.deduplicator.check_file_duplicate(file_hash)
            if existing_version is not None:
                warnings.append(
                    f"File hash duplicate: file matches version "
                    f"{existing_version.version_id} of document "
                    f"{existing_version.document_id}"
                )
                # Still continue – the caller may want to create a new document
                # pointing to the same content (e.g. from a different source).

            # ── 4. Save original file via StorageService ────────────────────
            self._update_progress(job_id, "saving_original", 0.20)
            # We need a document_id first; create a placeholder then move.
            # Instead, we create the document record first (step 7) then save.
            # But we need the document_id for the storage path.
            # Solution: generate document_id and version_id upfront.
            document_id = generate_id(DOCUMENT_PREFIX)
            version_id = generate_id(VERSION_PREFIX)

            content_bytes = file_path.read_bytes()
            saved_path = self.storage.save_original(
                document_id, version_id, original_filename, content_bytes
            )

            # ── 5. Parse document using appropriate parser ─────────────────
            self._update_progress(job_id, "parsing", 0.30)
            parser = get_parser(ext)
            if parser is None:
                raise ValueError(f"No parser found for extension '{ext}'")

            parsed: ParsedDocument = parser.parse(file_path)
            if parsed.warnings:
                warnings.extend(parsed.warnings)

            # ── 6. Compute content hash ────────────────────────────────────
            self._update_progress(job_id, "computing_content_hash", 0.35)
            content_hash = compute_content_hash(parsed.text)

            # ── 7. Create or find Document ─────────────────────────────────
            self._update_progress(job_id, "creating_document", 0.40)
            document = self._get_or_create_document(
                document_id=document_id,
                title=title or parsed.title or original_filename,
                source_id=source_id,
                document_type=document_type or "unknown",
                access_policy=access_policy,
                tags=tags,
                language=parsed.language or "zh",
                canonical_url=None,
                document_number=None,
            )

            # If a document already existed, use its document_id for storage.
            if document.document_id != document_id:
                # Re-save the file under the correct document_id.
                actual_version_id = generate_id(VERSION_PREFIX)
                saved_path = self.storage.save_original(
                    document.document_id, actual_version_id,
                    original_filename, content_bytes,
                )
                version_id = actual_version_id

            # ── 8. Create DocumentVersion ──────────────────────────────────
            self._update_progress(job_id, "creating_version", 0.45)
            # Save parsed JSON and raw text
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
                mime_type=self._ext_to_mime(ext),
                file_name=original_filename,
                file_path=str(saved_path),
                raw_text_path=str(raw_text_path),
                parsed_json_path=str(parsed_json_path),
                parser_name=parser.parser_name,
                parser_version=parser.parser_version,
                page_count=len(parsed.pages) or None,
                word_count=len(parsed.text.split()) if parsed.text else None,
                character_count=len(parsed.text) if parsed.text else None,
            )

            # Update document processing status
            document.content_status = "full_text"
            document.processing_status = "processing"
            document.current_version_id = version.version_id
            session.flush()

            # ── 9 & 10. Extract sections and create records ────────────────
            self._update_progress(job_id, "creating_sections", 0.55)
            section_records = self._create_sections(
                document.document_id, version.version_id, parsed
            )

            # ── 11 & 12. Generate chunks and create records ────────────────
            self._update_progress(job_id, "creating_chunks", 0.65)
            chunk_records = self._create_chunks(
                document.document_id,
                version.version_id,
                parsed,
                section_records,
            )

            # ── 13. Create EvidenceSpan for each chunk ─────────────────────
            self._update_progress(job_id, "creating_evidence", 0.75)
            self._create_evidence_spans(
                document.document_id,
                version.version_id,
                chunk_records,
                section_records,
            )

            # ── 14. Create ProvenanceRecord ────────────────────────────────
            self._update_progress(job_id, "creating_provenance", 0.85)
            self.evidence_repo.create_provenance(
                provenance_id=generate_id(PROVENANCE_PREFIX),
                resource_type="document_version",
                resource_id=version.version_id,
                source_id=source_id,
                acquired_by="file_upload",
                acquired_at=datetime.now(timezone.utc),
                parser_name=parser.parser_name,
                parser_version=parser.parser_version,
                input_hash=file_hash,
                output_hash=content_hash,
                parent_resource_id=document.document_id,
                operation="ingest_file",
                metadata_json={
                    "original_filename": original_filename,
                    "file_size": file_size,
                    "section_count": len(section_records),
                    "chunk_count": len(chunk_records),
                },
            )

            # ── 15. Update IngestionJob status ─────────────────────────────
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

            # ── 16. Return result ──────────────────────────────────────────
            return {
                "document_id": document.document_id,
                "version_id": version.version_id,
                "warnings": warnings,
                "section_count": len(section_records),
                "chunk_count": len(chunk_records),
            }

        except Exception as exc:
            logger.exception("File ingestion failed for job %s", job_id)
            session.rollback()
            self._mark_job_failed(job_id, str(exc), session)
            return {
                "error": str(exc),
                "job_id": job_id,
                "warnings": warnings,
            }

    # ── Document creation ──────────────────────────────────────────────────

    def _get_or_create_document(
        self,
        document_id: str,
        title: str,
        source_id: str | None,
        document_type: str,
        access_policy: str,
        tags: list[str] | None,
        language: str,
        canonical_url: str | None,
        document_number: str | None,
    ) -> Document:
        """Create a new Document or return an existing one (by content hash)."""
        doc = self.document_repo.get_by_document_id(document_id)
        if doc is not None:
            return doc

        doc = self.document_repo.create(
            document_id=document_id,
            source_id=source_id or "src_manual",
            canonical_title=title,
            document_type=document_type,
            language=language,
            access_policy=access_policy,
            content_status="metadata_only",
            processing_status="pending",
            canonical_url=canonical_url,
            document_number=document_number,
            metadata_json={"tags": tags} if tags else None,
        )
        return doc

    # ── Section creation ───────────────────────────────────────────────────

    def _create_sections(
        self,
        document_id: str,
        version_id: str,
        parsed: ParsedDocument,
    ) -> list[DocumentSection]:
        """Extract sections from parsed document and persist them."""
        section_data_list = self.section_splitter.split(parsed)

        # Map parent_index -> section_id for linking.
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

        # Build section_id lookup by section order_index.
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
        # Build section_id -> section record lookup for context.
        section_map: dict[str | None, DocumentSection] = {}
        for sec in section_records:
            section_map[sec.section_id] = sec

        records: list[EvidenceSpan] = []
        for chunk in chunk_records:
            # Determine context from the parent section.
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
            logger.exception(
                "Failed to mark job %s as failed", job_id
            )
            session.rollback()

    # ── Utility ────────────────────────────────────────────────────────────

    @staticmethod
    def _ext_to_mime(ext: str) -> str:
        """Map a file extension to a common MIME type."""
        mapping = {
            ".pdf": "application/pdf",
            ".md": "text/markdown",
            ".markdown": "text/markdown",
            ".mkd": "text/markdown",
            ".txt": "text/plain",
            ".text": "text/plain",
            ".html": "text/html",
            ".htm": "text/html",
            ".xhtml": "application/xhtml+xml",
            ".csv": "text/csv",
            ".tsv": "text/tab-separated-values",
        }
        return mapping.get(ext.lower(), "application/octet-stream")
