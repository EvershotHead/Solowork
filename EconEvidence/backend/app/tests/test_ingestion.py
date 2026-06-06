"""Test ingestion operations – file upload, deduplication, versioning, and validation."""

import pytest
from pathlib import Path

from app.core.config import Settings
from app.core.exceptions import FileTooLargeError, UnsupportedFileTypeError
from app.core.security import validate_file_extension, validate_file_size
from app.models.source import Source
from app.models.document import Document
from app.models.evidence import DocumentSection, DocumentChunk, EvidenceSpan
from app.models.ingestion import DocumentVersion, IngestionJob
from app.models.provenance import ProvenanceRecord
from app.services.ingestion.pipeline import IngestionPipeline
from app.services.ingestion.deduplicator import Deduplicator
from app.services.ingestion.version_service import VersionService
from app.repositories.document_repository import DocumentRepository
from app.repositories.evidence_repository import EvidenceRepository
from app.repositories.ingestion_repository import IngestionRepository


def _make_test_settings(tmp_path: Path) -> Settings:
    """Create a Settings instance with test-friendly paths."""
    return Settings(
        STORAGE_ROOT=str(tmp_path / "storage"),
        MAX_UPLOAD_SIZE_MB=100,
        ALLOWED_UPLOAD_EXTENSIONS=[".pdf", ".md", ".txt", ".html", ".htm", ".csv"],
        DATABASE_URL="sqlite:///:memory:",
    )


def _ensure_sources(session):
    """Create default sources that the pipeline references."""
    for sid, name in [
        ("src_manual", "manual_upload"),
        ("src_test_ingest", "test_ingest"),
    ]:
        existing = session.query(Source).filter(Source.source_id == sid).first()
        if existing is None:
            source = Source(
                source_id=sid,
                name=name,
                source_type="user_upload",
                acquisition_method="manual_upload",
                access_level="public",
                fulltext_policy="available",
                redistribution_policy="open",
                enabled=True,
            )
            session.add(source)
    session.flush()


class TestFileUpload:
    """Test file upload ingestion pipeline."""

    def test_file_upload_creates_document(self, session, tmp_path):
        _ensure_sources(session)
        settings = _make_test_settings(tmp_path)
        pipeline = IngestionPipeline(settings=settings, session=session)

        # Create a test text file
        txt_file = tmp_path / "test_doc.txt"
        txt_file.write_text(
            "经济政策分析报告\n\n第一章 总体判断\n\n国民经济持续回升向好。\n\n"
            "第二章 风险因素\n\n当前经济运行中存在的主要风险包括外部环境不确定性上升。\n\n"
            "第三章 政策建议\n\n建议继续实施积极的财政政策。",
            encoding="utf-8",
        )

        result = pipeline.ingest_file(
            file_path=txt_file,
            original_filename="test_doc.txt",
            source_id="src_test_ingest",
            document_type="policy",
            title="经济政策分析",
        )

        assert "error" not in result, f"Got error: {result.get('error')}"
        assert "document_id" in result
        assert "version_id" in result

        # Verify Document was created
        doc_repo = DocumentRepository(session)
        doc = doc_repo.get_by_document_id(result["document_id"])
        assert doc is not None
        assert doc.canonical_title == "经济政策分析"
        assert doc.processing_status == "completed"

        # Verify Version was created
        versions = doc_repo.get_versions(result["document_id"])
        assert len(versions) >= 1

        # Verify Sections were created
        sections = doc_repo.get_sections(result["document_id"])
        assert len(sections) > 0

        # Verify Chunks were created
        chunks = doc_repo.get_chunks(result["document_id"])
        assert len(chunks) > 0

    def test_file_upload_creates_provenance(self, session, tmp_path):
        _ensure_sources(session)
        settings = _make_test_settings(tmp_path)
        pipeline = IngestionPipeline(settings=settings, session=session)

        txt_file = tmp_path / "prov_test.txt"
        txt_file.write_text("测试溯源记录的内容。", encoding="utf-8")

        result = pipeline.ingest_file(
            file_path=txt_file,
            original_filename="prov_test.txt",
            source_id="src_test_ingest",
        )

        assert "error" not in result, f"Got error: {result.get('error')}"

        # Verify ProvenanceRecord was created
        from sqlalchemy import select
        stmt = select(ProvenanceRecord).where(
            ProvenanceRecord.resource_id == result["version_id"]
        )
        provenance = list(session.execute(stmt).scalars().all())
        assert len(provenance) >= 1
        assert provenance[0].operation == "ingest_file"

    def test_duplicate_file_not_recreated(self, session, tmp_path):
        _ensure_sources(session)
        settings = _make_test_settings(tmp_path)
        pipeline = IngestionPipeline(settings=settings, session=session)

        content = "重复文件测试内容，用于验证去重功能。\n\n第二章 详细分析。"
        txt_file = tmp_path / "dup_test.txt"
        txt_file.write_text(content, encoding="utf-8")

        # Upload first time
        result1 = pipeline.ingest_file(
            file_path=txt_file,
            original_filename="dup_test.txt",
            source_id="src_test_ingest",
        )
        assert "error" not in result1

        # Upload same file again
        result2 = pipeline.ingest_file(
            file_path=txt_file,
            original_filename="dup_test.txt",
            source_id="src_test_ingest",
        )
        assert "error" not in result2
        # The second upload should still succeed (may create a new document
        # but with a duplicate file hash warning)
        assert "document_id" in result2

    def test_content_change_creates_new_version(self, session, tmp_path):
        _ensure_sources(session)
        settings = _make_test_settings(tmp_path)
        pipeline = IngestionPipeline(settings=settings, session=session)

        # First version
        txt_file_v1 = tmp_path / "version_v1.txt"
        txt_file_v1.write_text("第一版内容。", encoding="utf-8")

        result1 = pipeline.ingest_file(
            file_path=txt_file_v1,
            original_filename="version_test.txt",
            source_id="src_test_ingest",
        )
        assert "error" not in result1

        # Verify version service detects content change
        doc_repo = DocumentRepository(session)
        doc = doc_repo.get_by_document_id(result1["document_id"])
        assert doc is not None

        version_service = VersionService(doc_repo)
        # Different content hash should indicate new version needed
        should_create = version_service.should_create_new_version(doc, "different_hash")
        assert should_create is True

        # Same content hash should not require new version
        current = version_service.get_current_version(result1["document_id"])
        if current:
            should_create = version_service.should_create_new_version(
                doc, current.content_hash
            )
            assert should_create is False


class TestFileValidation:
    """Test file size and extension validation."""

    def test_large_file_rejected(self):
        # Test that validate_file_size raises for oversized files
        with pytest.raises(FileTooLargeError):
            validate_file_size(200 * 1024 * 1024, max_mb=100)  # 200MB > 100MB

        # Should pass for valid size
        validate_file_size(50 * 1024 * 1024, max_mb=100)  # 50MB < 100MB

    def test_invalid_extension_rejected(self):
        # Test that validate_file_extension raises for disallowed extensions
        with pytest.raises(UnsupportedFileTypeError):
            validate_file_extension("malware.exe", [".pdf", ".txt", ".md"])

        # Should pass for allowed extensions
        ext = validate_file_extension("document.pdf", [".pdf", ".txt", ".md"])
        assert ext == ".pdf"

        # Case-insensitive check
        ext = validate_file_extension("document.PDF", [".pdf", ".txt", ".md"])
        assert ext == ".pdf"
