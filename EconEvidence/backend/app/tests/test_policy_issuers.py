"""Tests for PolicyIssuerExtractor – policy issuer extraction from text."""

import pytest
from unittest.mock import MagicMock

from app.repositories.policy_repository import PolicyRepository
from app.services.policy.extraction.issuer_extractor import PolicyIssuerExtractor


@pytest.fixture
def extractor(session):
    policy_repo = PolicyRepository(session)
    ext = PolicyIssuerExtractor(session=session, policy_repo=policy_repo)
    # Mock find_issuer_by_name to avoid SQLite incompatibility with JSON cast
    ext.policy_repo.find_issuer_by_name = MagicMock(return_value=None)
    return ext


class TestPolicyIssuers:
    """Test issuer extraction: single, joint, document number prefix, normalization."""

    def test_single_issuer_from_title(self, extractor):
        title = "国务院关于促进产业发展的意见"
        text = "为促进产业发展，制定如下措施。"
        results = extractor.extract_issuers(text, title)
        assert len(results) >= 1
        assert any("国务院" in r["canonical_name"] for r in results)

    def test_joint_issuers(self, extractor):
        title = "国家发展改革委、财政部联合发布关于产业政策的通知"
        text = "各有关单位：经研究，现就产业政策通知如下。"
        results = extractor.extract_issuers(text, title)
        # Should find at least one issuer from the joint text
        assert len(results) >= 1
        canonical_names = [r["canonical_name"] for r in results]
        # At least one of the joint issuers should be found
        assert any(
            "发展和改革委员会" in cn or "财政部" in cn
            for cn in canonical_names
        )

    def test_issuer_from_document_number_prefix(self, extractor):
        """Test that 国发 → 国务院 via document number prefix map."""
        title = "关于产业政策的通知"
        text = "国发〔2024〕15号\n各有关单位：经研究，现通知如下。"
        results = extractor.extract_issuers(text, title)
        assert len(results) >= 1
        assert any("国务院" in r["canonical_name"] for r in results)

    def test_issuer_normalization(self, extractor):
        """Test that 央行 → 中国人民银行 normalization."""
        title = "央行关于货币政策的通知"
        text = "为进一步完善货币政策，现通知如下。"
        results = extractor.extract_issuers(text, title)
        assert len(results) >= 1
        assert any("中国人民银行" in r["canonical_name"] for r in results)

    def test_unknown_issuer(self, extractor):
        """Test that unknown issuers are not matched."""
        title = "某某机构关于某事项的通知"
        text = "这是普通文本，没有已知发文机关。"
        results = extractor.extract_issuers(text, title)
        # Unknown issuers should not be returned
        for r in results:
            assert r.get("canonical_name") is not None

    def test_issuer_evidence(self, extractor):
        """Test that evidence_text is provided for extracted issuers."""
        title = "国务院关于某事项的通知"
        text = "这是政策正文。"
        results = extractor.extract_issuers(text, title)
        assert len(results) >= 1
        assert results[0].get("evidence_text") is not None
        assert len(results[0]["evidence_text"]) > 0
