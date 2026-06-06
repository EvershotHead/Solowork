"""Tests for PolicyDiffService – policy text comparison and diff generation."""

import pytest

from app.services.policy.comparison.policy_diff_service import PolicyDiffService


@pytest.fixture
def service():
    return PolicyDiffService()


class TestPolicyComparison:
    """Test policy diff: same text, added/removed/modified sections, metadata, empty content."""

    def test_same_text_no_changes(self, service):
        text = "第一条 总则\n本规定适用于全国范围内的产业管理。"
        result = service.compare_policies(text, text)
        assert len(result["added_sections"]) == 0
        assert len(result["removed_sections"]) == 0
        assert len(result["modified_sections"]) == 0
        assert "无差异" in result["summary"][-1] or len(result["summary"]) == 0 or "无差异" in "".join(result["summary"])

    def test_added_sections(self, service):
        left = "第一条 总则\n本规定适用于全国范围。"
        right = "第一条 总则\n本规定适用于全国范围。\n第二条 新增条款\n新增的条款内容。"
        result = service.compare_policies(left, right)
        assert len(result["added_sections"]) >= 1 or len(result["added_sentences"]) >= 1

    def test_removed_sections(self, service):
        left = "第一条 总则\n本规定适用于全国范围。\n第二条 删除条款\n将被删除的内容。"
        right = "第一条 总则\n本规定适用于全国范围。"
        result = service.compare_policies(left, right)
        assert len(result["removed_sections"]) >= 1 or len(result["removed_sentences"]) >= 1

    def test_modified_sections(self, service):
        left = "第一条 总则\n本规定适用于全国范围内的产业管理。"
        right = "第一条 总则\n本规定适用于全国范围内的经济管理。"
        result = service.compare_policies(left, right)
        assert len(result["modified_sections"]) >= 1 or len(result["added_sentences"]) >= 1

    def test_metadata_changes(self, service):
        left_meta = {"effective_date": "2024-07-01", "document_type": "通知"}
        right_meta = {"effective_date": "2024-08-01", "document_type": "通知"}
        result = service.compare_policies("相同文本", "相同文本", left_meta, right_meta)
        assert len(result["metadata_changes"]) >= 1
        fields = [c["field"] for c in result["metadata_changes"]]
        assert "effective_date" in fields

    def test_classification_changes(self, service):
        """Test that classification-related metadata changes are detected."""
        left_meta = {"policy_orientation": "supportive"}
        right_meta = {"policy_orientation": "restrictive"}
        result = service.compare_policies("相同文本", "相同文本", left_meta, right_meta)
        assert len(result["metadata_changes"]) >= 1
        orientation_change = next(
            (c for c in result["metadata_changes"] if c["field"] == "policy_orientation"),
            None,
        )
        assert orientation_change is not None
        assert orientation_change["left"] == "supportive"
        assert orientation_change["right"] == "restrictive"

    def test_empty_content_graceful(self, service):
        """Test that comparing empty content does not crash."""
        result = service.compare_policies("", "")
        assert isinstance(result, dict)
        assert "summary" in result
        result2 = service.compare_policies("有内容", "")
        assert isinstance(result2, dict)
        result3 = service.compare_policies("", "有内容")
        assert isinstance(result3, dict)
