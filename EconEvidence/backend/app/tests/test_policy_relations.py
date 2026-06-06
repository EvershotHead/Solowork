"""Tests for PolicyRelationService – relation extraction and manual creation."""

import pytest
from datetime import date

from app.core.ids import generate_id, POLICY_PREFIX, RELATION_PREFIX, DOCUMENT_PREFIX
from app.models.document import Document
from app.models.source import Source
from app.models.policy import PolicyProfile, PolicyRelation
from app.repositories.policy_repository import PolicyRepository
from app.services.policy.comparison.policy_relation_service import PolicyRelationService


def _ensure_source(session, source_id="src_test"):
    """Create a source row to satisfy FK constraints."""
    existing = session.query(Source).filter_by(source_id=source_id).first()
    if existing:
        return existing
    src = Source(
        source_id=source_id,
        name=source_id,
        display_name="测试来源",
        source_type="government",
        acquisition_method="api",
        access_level="public",
        fulltext_policy="open",
        redistribution_policy="open",
    )
    session.add(src)
    session.flush()
    return src


def _create_document(session, source_id="src_test"):
    """Create a document row to satisfy FK constraints."""
    _ensure_source(session, source_id)
    doc_id = generate_id(DOCUMENT_PREFIX)
    doc = Document(
        document_id=doc_id,
        source_id=source_id,
        canonical_title="测试文档",
        document_type="policy",
        language="zh",
        processing_status="pending",
        content_status="metadata_only",
    )
    session.add(doc)
    session.flush()
    return doc


@pytest.fixture
def policy_repo(session):
    return PolicyRepository(session)


@pytest.fixture
def relation_service(session, policy_repo):
    return PolicyRelationService(session=session, policy_repo=policy_repo)


def _create_policy(policy_repo, session, title, document_number=None):
    """Helper to create a test policy with proper FK references."""
    doc = _create_document(session)
    return policy_repo.create_policy(
        policy_id=generate_id(POLICY_PREFIX),
        document_id=doc.document_id,
        policy_title=title,
        document_number=document_number,
        document_type="unknown",
        legal_level="unknown",
        validity_status="unknown",
        policy_orientation="unknown",
    )


class TestPolicyRelations:
    """Test relation extraction: amends, repeals, replaces, implements, draft, etc."""

    def test_amends_relation(self, relation_service, policy_repo, session):
        policy = _create_policy(policy_repo, session, "关于修订产业政策的通知")
        session.flush()

        text = "对《产业政策原版》进行修订，调整相关条款。"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        assert len(results) >= 1
        amends = next((r for r in results if r["relation_type"] == "amends"), None)
        assert amends is not None
        assert amends["referenced_title"] == "产业政策原版"

    def test_repeals_relation(self, relation_service, policy_repo, session):
        policy = _create_policy(policy_repo, session, "关于废止旧政策的通知")
        session.flush()

        text = "《旧版政策文件》同时废止。"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        assert len(results) >= 1
        repeals = next((r for r in results if r["relation_type"] == "repeals"), None)
        assert repeals is not None
        assert repeals["referenced_title"] == "旧版政策文件"

    def test_replaces_relation(self, relation_service, policy_repo, session):
        policy = _create_policy(policy_repo, session, "关于新政策的通知")
        session.flush()

        text = "本通知自2024年7月1日实施之日起替代《旧版政策》"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        assert len(results) >= 1
        replaces = next((r for r in results if r["relation_type"] == "replaces"), None)
        assert replaces is not None
        assert replaces["referenced_title"] == "旧版政策"

    def test_implements_relation(self, relation_service, policy_repo, session):
        policy = _create_policy(policy_repo, session, "关于实施上位法的细则")
        session.flush()

        text = "根据《中华人民共和国上位法》制定本实施细则。"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        assert len(results) >= 1
        implements = next((r for r in results if r["relation_type"] == "implements"), None)
        assert implements is not None
        assert implements["referenced_title"] == "中华人民共和国上位法"

    def test_draft_final_relation(self, relation_service, policy_repo, session):
        policy = _create_policy(policy_repo, session, "关于产业政策的意见（征求意见稿）")
        session.flush()

        text = "现就《关于产业政策的意见》征求意见稿公开征求意见。"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        # draft_of relation should be detected
        draft = next((r for r in results if r["relation_type"] == "draft_of"), None)
        assert draft is not None

    def test_unresolved_reference(self, relation_service, policy_repo, session):
        """Test that a referenced title not in DB has resolution_status='unresolved'."""
        policy = _create_policy(policy_repo, session, "关于修订政策的通知")
        session.flush()

        text = "对《不存在的政策文件》进行修订。"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        assert len(results) >= 1
        assert results[0]["resolution_status"] == "unresolved"
        assert results[0]["target_policy_id"] is None

    def test_low_confidence_needs_review(self, relation_service, policy_repo, session):
        """Test that low-confidence relations are flagged for review."""
        policy = _create_policy(policy_repo, session, "关于征求意见的通知")
        session.flush()

        text = "本文件为征求意见稿"
        title = policy.policy_title
        results = relation_service.extract_relations(policy.policy_id, text, title)
        # draft_of has confidence 0.6, which is < 0.7, so needs_review=True
        for r in results:
            if r["relation_type"] == "draft_of":
                assert r["needs_review"] is True

    def test_manual_relation_creation(self, relation_service, policy_repo, session):
        """Test creating a manual relation between two policies."""
        source = _create_policy(policy_repo, session, "源政策")
        target = _create_policy(policy_repo, session, "目标政策")
        session.flush()

        result = relation_service.create_manual_relation(
            source_policy_id=source.policy_id,
            target_policy_id=target.policy_id,
            relation_type="implements",
        )
        assert result["relation_type"] == "implements"
        assert result["source_policy_id"] == source.policy_id
        assert result["target_policy_id"] == target.policy_id
        assert result["confidence"] == 1.0
        assert result["verified"] is True
