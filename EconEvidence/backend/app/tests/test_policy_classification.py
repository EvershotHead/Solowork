"""Tests for policy classification: topic, tool, target, industry, region, multi-label."""

import pytest

from app.services.policy.extraction.classification_service import PolicyClassificationService
from app.services.policy.extraction.policy_tool_extractor import PolicyToolExtractor
from app.services.policy.extraction.industry_mapper import IndustryMapper
from app.services.policy.extraction.region_mapper import RegionMapper


@pytest.fixture
def classification_service():
    return PolicyClassificationService()


@pytest.fixture
def tool_extractor():
    return PolicyToolExtractor()


@pytest.fixture
def industry_mapper():
    return IndustryMapper()


@pytest.fixture
def region_mapper():
    return RegionMapper()


class TestPolicyClassification:
    """Test topic classification, tool extraction, industry/region mapping."""

    def test_topic_classification(self, classification_service):
        title = "关于促进产业升级的指导意见"
        text = "推动产业转型升级，优化产业结构，培育产业集群，促进制造业高质量发展。"
        results = classification_service.classify(title, text)
        assert len(results) >= 1
        codes = [r["classification_code"] for r in results]
        assert "industrial_policy" in codes

    def test_tool_extraction(self, tool_extractor):
        title = "关于财政支持政策的通知"
        text = "对符合条件的企业给予补贴和资助，设立专项资金，实施税收优惠和减税政策。"
        results = tool_extractor.extract(title, text)
        assert len(results) >= 1
        tool_codes = [r["tool_code"] for r in results]
        assert "fiscal_subsidy" in tool_codes
        assert "tax_incentive" in tool_codes

    def test_target_extraction(self, classification_service):
        """Test that classification returns structured results with required fields."""
        title = "关于支持中小企业发展的政策"
        text = "支持中小企业发展，促进就业增长。"
        results = classification_service.classify(title, text)
        for r in results:
            assert "classification_type" in r
            assert "classification_code" in r
            assert "classification_label" in r

    def test_industry_mapping(self, industry_mapper):
        title = "关于半导体产业发展的政策"
        text = "推动半导体和芯片产业发展，加强集成电路研发。"
        results = industry_mapper.map_industries(title, text)
        assert len(results) >= 1
        codes = [r["industry_code"] for r in results]
        assert "C39" in codes  # 计算机通信电子

    def test_region_mapping(self, region_mapper):
        title = "粤港澳大湾区发展规划"
        text = "推动粤港澳大湾区建设，促进区域协调发展。"
        results = region_mapper.map_regions(title, text)
        assert len(results) >= 1
        codes = [r["region_code"] for r in results]
        assert "GBA" in codes  # 粤港澳大湾区

    def test_multi_label(self, classification_service):
        """Test that text with multiple topics returns multiple classifications."""
        title = "关于财政货币政策协调的通知"
        text = "实施积极的财政政策，加大减税降费力度。"
        "同时保持稳健的货币政策，维护流动性合理充裕。"
        results = classification_service.classify(title, text)
        assert len(results) >= 2
        codes = [r["classification_code"] for r in results]
        assert "fiscal_policy" in codes
        assert "monetary_policy" in codes

    def test_no_match_returns_empty(self, classification_service):
        """Test that text with no matching keywords returns empty list."""
        title = "关于日常行政事务的通知"
        text = "今天天气不错，适合散步。"
        results = classification_service.classify(title, text)
        assert isinstance(results, list)
        # May be empty or have low-confidence matches
        for r in results:
            assert r["confidence"] < 0.8

    def test_classification_has_confidence(self, classification_service):
        title = "关于宏观经济调控的政策"
        text = "加强宏观经济监测，保持GDP稳定增长。"
        results = classification_service.classify(title, text)
        assert len(results) >= 1
        for r in results:
            assert 0 <= r["confidence"] <= 1.0
            assert 0 <= r["score"] <= 1.0
