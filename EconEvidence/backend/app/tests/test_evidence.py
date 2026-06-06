"""Test evidence operations – creation, location, citation formatting."""

import pytest

from app.core.ids import EVIDENCE_PREFIX, generate_id
from app.models.source import Source
from app.models.document import Document
from app.models.evidence import EvidenceSpan, DocumentSection, DocumentChunk
from app.models.ingestion import DocumentVersion
from app.services.evidence.evidence_service import EvidenceService
from app.services.evidence.citation_service import CitationService


def _create_test_source(session, source_id="src_test"):
    """Helper to create a test source."""
    source = Source(
        source_id=source_id,
        name="test_source",
        source_type="user_upload",
        acquisition_method="manual_upload",
        access_level="public",
        fulltext_policy="available",
        redistribution_policy="open",
        enabled=True,
    )
    session.add(source)
    session.flush()
    return source


def _create_test_document(session, doc_id="doc_evid_test", source_id="src_test"):
    """Helper to create a test document with a version."""
    # Ensure source exists
    _create_test_source(session, source_id)

    doc = Document(
        document_id=doc_id,
        source_id=source_id,
        canonical_title="经济政策分析报告",
        document_type="policy",
        language="zh",
        processing_status="completed",
        content_status="full_text",
    )
    session.add(doc)
    session.flush()

    version = DocumentVersion(
        version_id=generate_id("ver"),
        document_id=doc_id,
        version_number=1,
        content_hash="abc123",
        is_current=True,
    )
    session.add(version)
    session.flush()

    return doc, version


class TestEvidenceCreation:
    """Test creating and retrieving evidence spans."""

    def test_create_evidence_span(self, session):
        doc, version = _create_test_document(session)
        service = EvidenceService(session)

        evidence = service.create_evidence(
            document_id=doc.document_id,
            version_id=version.version_id,
            quoted_text="国民经济持续回升向好",
            evidence_type="text_segment",
            extraction_method="parser",
            char_start=10,
            char_end=20,
        )

        assert evidence.evidence_id is not None
        assert evidence.evidence_id.startswith("evid_")
        assert evidence.quoted_text == "国民经济持续回升向好"
        assert evidence.evidence_type == "text_segment"
        assert evidence.confidence == 1.0

    def test_evidence_locates_document_version(self, session):
        doc, version = _create_test_document(session)
        service = EvidenceService(session)

        evidence = service.create_evidence(
            document_id=doc.document_id,
            version_id=version.version_id,
            quoted_text="测试引用文本",
        )

        # Retrieve with full context
        result = service.get_evidence(evidence.evidence_id)
        assert result is not None
        assert result["document"] is not None
        assert result["document"]["document_id"] == doc.document_id
        assert result["document"]["title"] == "经济政策分析报告"

    def test_evidence_has_page_or_char_range(self, session):
        doc, version = _create_test_document(session)
        service = EvidenceService(session)

        # Evidence with char range
        evidence = service.create_evidence(
            document_id=doc.document_id,
            version_id=version.version_id,
            quoted_text="具有字符范围的证据",
            char_start=100,
            char_end=120,
            page_number=3,
        )

        assert evidence.char_start == 100
        assert evidence.char_end == 120
        assert evidence.page_number == 3

        # Evidence with only page number
        evidence2 = service.create_evidence(
            document_id=doc.document_id,
            version_id=version.version_id,
            quoted_text="仅有页码的证据",
            page_number=5,
        )

        assert evidence2.page_number == 5

    def test_manual_evidence_creation(self, session):
        doc, version = _create_test_document(session)
        service = EvidenceService(session)

        evidence = service.create_evidence(
            document_id=doc.document_id,
            version_id=version.version_id,
            quoted_text="手动创建的证据文本",
            evidence_type="manual_highlight",
            extraction_method="manual",
            confidence=0.9,
            verified=True,
            created_by="user_test",
        )

        assert evidence.evidence_type == "manual_highlight"
        assert evidence.extraction_method == "manual"
        assert evidence.confidence == 0.9
        assert evidence.verified is True
        assert evidence.created_by == "user_test"


class TestCitationFormat:
    """Test CitationService.format_citation."""

    def test_citation_format(self):
        # Basic citation with title only
        citation = CitationService.format_citation("产业政策白皮书")
        assert citation == "《产业政策白皮书》"

        # Citation with page number
        citation = CitationService.format_citation("产业政策白皮书", page_number=5)
        assert "《产业政策白皮书》" in citation
        assert "第 5 页" in citation

        # Citation with section title
        citation = CitationService.format_citation(
            "产业政策白皮书", section_title="第三章"
        )
        assert "第三章章节" in citation

        # Citation with quoted text
        citation = CitationService.format_citation(
            "产业政策白皮书",
            quoted_text="支持先进制造业数字化转型",
        )
        assert "「支持先进制造业数字化转型」" in citation

        # Citation with source URL
        citation = CitationService.format_citation(
            "产业政策白皮书",
            source_url="https://example.com/policy",
        )
        assert "来源：https://example.com/policy" in citation

        # Full citation
        citation = CitationService.format_citation(
            document_title="经济监测报告",
            page_number=12,
            section_title="风险分析",
            quoted_text="外部环境不确定性上升",
            source_url="https://example.com/report",
        )
        assert "《经济监测报告》" in citation
        assert "第 12 页" in citation
        assert "风险分析章节" in citation
        assert "外部环境不确定性上升" in citation
        assert "来源" in citation

    def test_long_quoted_text_truncated(self):
        long_text = "这是一段非常长的引用文本" * 10
        citation = CitationService.format_citation(
            "报告", quoted_text=long_text
        )
        assert "……" in citation
        assert len(citation) < len(long_text) + 50
