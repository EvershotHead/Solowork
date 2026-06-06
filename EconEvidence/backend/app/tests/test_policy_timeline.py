"""Tests for PolicyTimelineService – timeline event generation and filtering."""

import pytest
from datetime import date, datetime, timezone

from app.core.ids import generate_id, POLICY_PREFIX, ISSUER_PREFIX, CLASSIFICATION_PREFIX, RELATION_PREFIX, DOCUMENT_PREFIX
from app.models.document import Document
from app.models.source import Source
from app.models.policy import PolicyProfile, PolicyIssuer, PolicyIssuerLink, PolicyClassification, PolicyRelation
from app.repositories.policy_repository import PolicyRepository
from app.services.policy.timeline.policy_timeline_service import PolicyTimelineService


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
def timeline_service(session, policy_repo):
    return PolicyTimelineService(session=session, policy_repo=policy_repo)


def _create_policy_with_dates(policy_repo, session, title, publish_date=None,
                               effective_date=None, expiry_date=None, repeal_date=None, **kwargs):
    """Helper to create a policy with specific dates and proper FK references."""
    doc = _create_document(session)
    return policy_repo.create_policy(
        policy_id=generate_id(POLICY_PREFIX),
        document_id=doc.document_id,
        policy_title=title,
        document_type=kwargs.get("document_type", "unknown"),
        legal_level="unknown",
        validity_status=kwargs.get("validity_status", "unknown"),
        policy_orientation="unknown",
        publish_date=publish_date,
        effective_date=effective_date,
        expiry_date=expiry_date,
        repeal_date=repeal_date,
    )


class TestPolicyTimeline:
    """Test timeline events: published, effective, expired, amended, filtering, sorting."""

    def test_published_event(self, timeline_service, policy_repo, session):
        policy = _create_policy_with_dates(
            policy_repo, session,
            "关于发布的通知",
            publish_date=date(2024, 3, 15),
        )
        session.flush()

        result = timeline_service.get_timeline()
        events = result["events"]
        published = [e for e in events if e["event_type"] == "published"]
        assert len(published) >= 1
        assert published[0]["event_date"] == date(2024, 3, 15)

    def test_effective_event(self, timeline_service, policy_repo, session):
        policy = _create_policy_with_dates(
            policy_repo, session,
            "关于生效的通知",
            publish_date=date(2024, 1, 1),
            effective_date=date(2024, 7, 1),
        )
        session.flush()

        result = timeline_service.get_timeline()
        events = result["events"]
        effective = [e for e in events if e["event_type"] == "effective"]
        assert len(effective) >= 1
        assert effective[0]["event_date"] == date(2024, 7, 1)

    def test_expired_event(self, timeline_service, policy_repo, session):
        policy = _create_policy_with_dates(
            policy_repo, session,
            "关于有效期的通知",
            publish_date=date(2024, 1, 1),
            expiry_date=date(2028, 12, 31),
        )
        session.flush()

        result = timeline_service.get_timeline()
        events = result["events"]
        expires = [e for e in events if e["event_type"] == "expires"]
        assert len(expires) >= 1
        assert expires[0]["event_date"] == date(2028, 12, 31)

    def test_amended_event(self, timeline_service, policy_repo, session):
        policy = _create_policy_with_dates(
            policy_repo, session,
            "关于修订的通知",
            publish_date=date(2024, 1, 1),
        )
        session.flush()

        # Create an amendment relation
        policy_repo.create_relation(
            relation_id=generate_id(RELATION_PREFIX),
            source_policy_id=policy.policy_id,
            target_policy_id=None,
            relation_type="amends",
            effective_date=date(2024, 6, 1),
            confidence=0.8,
            resolution_status="unresolved",
        )
        session.flush()

        result = timeline_service.get_timeline()
        events = result["events"]
        amended = [e for e in events if e["event_type"] == "amended"]
        assert len(amended) >= 1
        assert amended[0]["event_date"] == date(2024, 6, 1)

    def test_timeline_date_filtering(self, timeline_service, policy_repo, session):
        # Create two policies with different dates
        _create_policy_with_dates(
            policy_repo, session,
            "早期政策",
            publish_date=date(2023, 1, 1),
        )
        _create_policy_with_dates(
            policy_repo, session,
            "近期政策",
            publish_date=date(2024, 6, 1),
        )
        session.flush()

        # Filter to only 2024
        result = timeline_service.get_timeline(
            date_from=date(2024, 1, 1),
            date_to=date(2024, 12, 31),
        )
        events = result["events"]
        for e in events:
            assert e["event_date"] >= date(2024, 1, 1)
            assert e["event_date"] <= date(2024, 12, 31)

    def test_timeline_sorted_by_date(self, timeline_service, policy_repo, session):
        _create_policy_with_dates(
            policy_repo, session,
            "较新政策",
            publish_date=date(2024, 6, 1),
        )
        _create_policy_with_dates(
            policy_repo, session,
            "较旧政策",
            publish_date=date(2023, 1, 1),
        )
        session.flush()

        result = timeline_service.get_timeline()
        events = result["events"]
        # Events should be sorted by date descending
        for i in range(len(events) - 1):
            assert events[i]["event_date"] >= events[i + 1]["event_date"]
