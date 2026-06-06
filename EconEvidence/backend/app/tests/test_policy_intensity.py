"""Tests for PolicyIntensityService – intensity score, features, levels, disclaimer."""

import pytest

from app.services.policy.extraction.intensity_service import PolicyIntensityService


@pytest.fixture
def service():
    return PolicyIntensityService()


class TestPolicyIntensity:
    """Test intensity score calculation, features, levels, and disclaimer."""

    def test_score_range_0_to_100(self, service):
        title = "关于某事项的通知"
        text = "这是一份普通的通知文件。"
        result = service.calculate_intensity(title, text)
        assert 0 <= result["score"] <= 100

    def test_high_mandatory_language_increases_score(self, service):
        low_title = "关于某事项的指导意见"
        low_text = "建议各部门参考执行。"

        high_title = "关于严格执行规定的通知"
        high_text = "必须严格执行，应当确保落实，要求各部门务必完成，严禁违规操作。"

        low_result = service.calculate_intensity(low_title, low_text)
        high_result = service.calculate_intensity(high_title, high_text)
        assert high_result["score"] > low_result["score"]

    def test_financial_support_increases_score(self, service):
        no_finance_title = "关于规范管理的通知"
        no_finance_text = "各部门按照规定做好管理工作。"

        finance_title = "关于财政支持政策的通知"
        finance_text = "设立专项资金，给予补贴和资助，加大财政支持力度，安排奖补资金。"

        no_finance_result = service.calculate_intensity(no_finance_title, no_finance_text)
        finance_result = service.calculate_intensity(finance_title, finance_text)
        assert finance_result["score"] > no_finance_result["score"]

    def test_quantitative_target_increases_score(self, service):
        no_target_title = "关于促进发展的意见"
        no_target_text = "促进经济持续健康发展。"

        target_title = "关于经济发展目标的通知"
        target_text = "GDP增长达到5%以上，新增就业100万人，减少碳排放3亿吨，提高效率2倍。"

        no_target_result = service.calculate_intensity(no_target_title, no_target_text)
        target_result = service.calculate_intensity(target_title, target_text)
        assert target_result["score"] > no_target_result["score"]

    def test_missing_implementation_detail_lowers_score(self, service):
        detailed_title = "关于实施细则的通知"
        detailed_text = "制定实施细则和操作流程，明确实施方案和执行标准，提供操作指南。"

        vague_title = "关于政策方向的意见"
        vague_text = "推动相关工作，加强协调配合。"

        detailed_result = service.calculate_intensity(detailed_title, detailed_text)
        vague_result = service.calculate_intensity(vague_title, vague_text)
        assert detailed_result["score"] > vague_result["score"]

    def test_score_reproducible(self, service):
        title = "关于产业政策的指导意见"
        text = "必须落实产业政策，设立专项资金，GDP增长达到5%以上。"
        result1 = service.calculate_intensity(title, text)
        result2 = service.calculate_intensity(title, text)
        assert result1["score"] == result2["score"]

    def test_feature_values_present(self, service):
        title = "关于严格执行财政支持的通知"
        text = "必须严格执行，设立专项资金，给予补贴。"
        result = service.calculate_intensity(title, text)
        assert "features" in result
        assert len(result["features"]) > 0
        for feat in result["features"]:
            assert "name" in feat
            assert "raw_value" in feat
            assert "weighted_value" in feat

    def test_intensity_level(self, service):
        """Test that level is one of: unknown, low, medium, high."""
        title = "关于某事项的通知"
        text = "一般性通知。"
        result = service.calculate_intensity(title, text)
        assert result["level"] in ("unknown", "low", "medium", "high")

        # High intensity text
        high_title = "关于严格执行的通知"
        high_text = (
            "必须严格执行，应当确保落实，要求各部门务必完成。"
            "设立专项资金，给予补贴资助和奖励。"
            "GDP增长达到5%以上，新增就业100万人。"
            "制定实施细则和操作流程，明确实施方案。"
            "加强监督检查，对违规行为进行处罚和问责。"
            "截至2025年12月底前完成。"
            "明确责任部门和牵头单位。"
            "完善配套措施和保障措施。"
        )
        high_result = service.calculate_intensity(high_title, high_text)
        assert high_result["level"] in ("unknown", "low", "medium", "high")

    def test_disclaimer_present(self, service):
        title = "关于某事项的通知"
        text = "一般性通知。"
        result = service.calculate_intensity(title, text)
        assert "explanation" in result
        assert "不代表政策真实效果" in result["explanation"]
