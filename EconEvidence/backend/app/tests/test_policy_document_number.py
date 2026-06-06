"""Tests for PolicyDocumentNumberExtractor – Chinese policy document number extraction."""

import pytest

from app.services.policy.extraction.document_number_extractor import PolicyDocumentNumberExtractor


@pytest.fixture
def extractor():
    return PolicyDocumentNumberExtractor()


class TestPolicyDocumentNumber:
    """Test document number extraction, normalization, and edge cases."""

    def test_standard_document_number(self, extractor):
        text = "为贯彻落实相关政策，现制定如下措施。"
        title = "国务院关于促进产业发展的意见 国发〔2024〕15号"
        result = extractor.extract(text, title)
        assert result is not None
        assert result["prefix"] == "国发"
        assert result["year"] == 2024
        assert result["number"] == 15
        assert result["confidence"] >= 0.9

    def test_bracket_normalization(self, extractor):
        """Test that 【】 brackets are normalized to 〔〕."""
        text = "国发【2024】15号"
        title = "关于政策的通知"
        result = extractor.extract(text, title)
        assert result is not None
        assert "〔2024〕" in result["normalized"]
        assert result["prefix"] == "国发"

    def test_fullwidth_brackets(self, extractor):
        """Test that ［］ fullwidth brackets are normalized to 〔〕."""
        text = "国办发［2024］5号"
        title = "关于政策的通知"
        result = extractor.extract(text, title)
        assert result is not None
        assert "〔2024〕" in result["normalized"]

    def test_announcement_format(self, extractor):
        """Test 公告YYYY年第N号 format."""
        text = "公告2024年第3号"
        title = "关于发布公告的通知"
        result = extractor.extract(text, title)
        assert result is not None
        assert result["prefix"] == "公告"
        assert result["year"] == 2024
        assert result["number"] == 3

    def test_no_document_number(self, extractor):
        """Test that None is returned when no document number is found."""
        text = "这是一段普通的文本，没有任何发文字号。"
        title = "关于日常工作的通知"
        result = extractor.extract(text, title)
        assert result is None

    def test_year_not_mistaken_as_doc_number(self, extractor):
        """Test that a standalone year is not mistaken for a document number."""
        text = "2024年我国经济保持了稳定增长。"
        title = "经济形势分析报告"
        result = extractor.extract(text, title)
        assert result is None

    def test_joint_issuer_number(self, extractor):
        """Test joint issuer document number like 工信部联规〔2024〕88号."""
        text = "工信部联规〔2024〕88号"
        title = "关于联合发布政策的通知"
        result = extractor.extract(text, title)
        assert result is not None
        assert result["prefix"] == "工信部联规"
        assert result["year"] == 2024
        assert result["number"] == 88
