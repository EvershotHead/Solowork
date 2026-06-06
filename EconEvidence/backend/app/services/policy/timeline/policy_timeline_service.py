"""PolicyTimelineService – generate and query policy timeline events."""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.ids import generate_id
from app.models.policy import (
    PolicyClassification,
    PolicyIssuer,
    PolicyIssuerLink,
    PolicyProfile,
    PolicyRelation,
)
from app.repositories.policy_repository import PolicyRepository

logger = logging.getLogger(__name__)

# ── Event type constants ──────────────────────────────────────────────────

EVENT_PUBLISHED = "published"
EVENT_ISSUED = "issued"
EVENT_EFFECTIVE = "effective"
EVENT_EXPIRES = "expires"
EVENT_REPEALED = "repealed"
EVENT_AMENDED = "amended"
EVENT_REPLACED = "replaced"
EVENT_INTERPRETATION_PUBLISHED = "interpretation_published"
EVENT_ATTACHMENT_ADDED = "attachment_added"
EVENT_VERSION_CREATED = "version_created"
EVENT_MANUAL_REVIEWED = "manual_reviewed"

_ALL_EVENT_TYPES: list[str] = [
    EVENT_PUBLISHED,
    EVENT_ISSUED,
    EVENT_EFFECTIVE,
    EVENT_EXPIRES,
    EVENT_REPEALED,
    EVENT_AMENDED,
    EVENT_REPLACED,
    EVENT_INTERPRETATION_PUBLISHED,
    EVENT_ATTACHMENT_ADDED,
    EVENT_VERSION_CREATED,
    EVENT_MANUAL_REVIEWED,
]


class PolicyTimelineService:
    """Generate and query policy timeline events.

    Converts policy date fields and relation changes into discrete timeline
    events that can be filtered, paginated, and returned to the API layer.
    """

    def __init__(self, session: Session, policy_repo: PolicyRepository) -> None:
        self.session = session
        self.policy_repo = policy_repo

    def get_timeline(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        issuer_id: str | None = None,
        topic: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        document_type: str | None = None,
        validity_status: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        """Get policy timeline events.

        Event types: published, issued, effective, expires, repealed, amended,
        replaced, interpretation_published, attachment_added, version_created,
        manual_reviewed

        Returns:
        {
            "events": [
                {
                    "event_id": "evt_...",
                    "event_type": "published",
                    "event_date": "2026-06-01",
                    "policy_id": "pol_...",
                    "title": "...",
                    "issuer_names": ["国务院"],
                    "topics": ["产业政策"],
                    "industries": ["制造业"]
                }
            ],
            "total": 100
        }
        """
        # Build base query for policies
        base = select(PolicyProfile)

        # Apply filters
        if document_type is not None:
            base = base.where(PolicyProfile.document_type == document_type)
        if validity_status is not None:
            base = base.where(PolicyProfile.validity_status == validity_status)
        if date_from is not None:
            base = base.where(PolicyProfile.publish_date >= date_from)
        if date_to is not None:
            base = base.where(PolicyProfile.publish_date <= date_to)

        # Issuer filter via join
        if issuer_id is not None:
            base = base.join(
                PolicyIssuerLink,
                PolicyProfile.policy_id == PolicyIssuerLink.policy_id,
            ).where(PolicyIssuerLink.issuer_id == issuer_id)

        # Classification filters via join
        if topic is not None or industry is not None:
            base = base.join(
                PolicyClassification,
                PolicyProfile.policy_id == PolicyClassification.policy_id,
            )
            if topic is not None:
                base = base.where(
                    and_(
                        PolicyClassification.classification_type == "topic",
                        PolicyClassification.classification_code == topic,
                    )
                )
            if industry is not None:
                base = base.where(
                    and_(
                        PolicyClassification.classification_type == "industry",
                        PolicyClassification.classification_code == industry,
                    )
                )

        # Region filter
        if region is not None:
            base = base.where(
                PolicyProfile.geographic_scope.ilike(f"%{region}%")
            )

        # Fetch matching policies
        policies = list(self.session.execute(base).scalars().all())

        # Build events from all matching policies
        all_events: list[dict] = []
        for policy in policies:
            policy_events = self._build_events_from_policy(policy)
            all_events.extend(policy_events)

        # Filter events by date range (applied to event_date, not publish_date)
        if date_from is not None:
            all_events = [e for e in all_events if e["event_date"] >= date_from]
        if date_to is not None:
            all_events = [e for e in all_events if e["event_date"] <= date_to]

        # Sort by event_date descending
        all_events.sort(key=lambda e: e["event_date"], reverse=True)

        total = len(all_events)

        # Paginate
        offset = (page - 1) * page_size
        page_events = all_events[offset:offset + page_size]

        return {
            "events": page_events,
            "total": total,
        }

    def _build_events_from_policy(self, policy: PolicyProfile) -> list[dict]:
        """Build timeline events from a single policy's date fields and metadata.

        Generates one event per meaningful date on the policy.
        """
        events: list[dict] = []

        # Pre-fetch issuer names and classifications for this policy
        issuer_names = self._get_issuer_names(policy.policy_id)
        topics = self._get_classification_labels(policy.policy_id, "topic")
        industries = self._get_classification_labels(policy.policy_id, "industry")

        base_event = {
            "policy_id": policy.policy_id,
            "title": policy.policy_title,
            "issuer_names": issuer_names,
            "topics": topics,
            "industries": industries,
        }

        # Published event
        if policy.publish_date is not None:
            events.append({
                **base_event,
                "event_id": generate_id("evt"),
                "event_type": EVENT_PUBLISHED,
                "event_date": policy.publish_date,
            })

        # Issued event
        if policy.issue_date is not None and policy.issue_date != policy.publish_date:
            events.append({
                **base_event,
                "event_id": generate_id("evt"),
                "event_type": EVENT_ISSUED,
                "event_date": policy.issue_date,
            })

        # Effective event
        if policy.effective_date is not None:
            events.append({
                **base_event,
                "event_id": generate_id("evt"),
                "event_type": EVENT_EFFECTIVE,
                "event_date": policy.effective_date,
            })

        # Expires event
        if policy.expiry_date is not None:
            events.append({
                **base_event,
                "event_id": generate_id("evt"),
                "event_type": EVENT_EXPIRES,
                "event_date": policy.expiry_date,
            })

        # Repealed event
        if policy.repeal_date is not None:
            events.append({
                **base_event,
                "event_id": generate_id("evt"),
                "event_type": EVENT_REPEALED,
                "event_date": policy.repeal_date,
            })

        # Amended / replaced events from relations
        relations = self.policy_repo.get_relations_for_policy(policy.policy_id)
        for relation in relations:
            if relation.relation_type == "amends" and relation.effective_date is not None:
                events.append({
                    **base_event,
                    "event_id": generate_id("evt"),
                    "event_type": EVENT_AMENDED,
                    "event_date": relation.effective_date,
                })
            elif relation.relation_type == "replaces" and relation.effective_date is not None:
                events.append({
                    **base_event,
                    "event_id": generate_id("evt"),
                    "event_type": EVENT_REPLACED,
                    "event_date": relation.effective_date,
                })

        # Interpretation published
        if policy.is_interpretation:
            interp_date = policy.publish_date or policy.effective_date
            if interp_date is not None:
                events.append({
                    **base_event,
                    "event_id": generate_id("evt"),
                    "event_type": EVENT_INTERPRETATION_PUBLISHED,
                    "event_date": interp_date,
                })

        # Manual reviewed event
        if policy.manual_review_status in ("reviewed", "approved"):
            review_date = policy.updated_at
            if review_date is not None:
                events.append({
                    **base_event,
                    "event_id": generate_id("evt"),
                    "event_type": EVENT_MANUAL_REVIEWED,
                    "event_date": review_date.date() if hasattr(review_date, "date") else review_date,
                })

        return events

    # ── Private helpers ────────────────────────────────────────────────────

    def _get_issuer_names(self, policy_id: str) -> list[str]:
        """Get issuer canonical names for a policy."""
        links = self.policy_repo.get_issuers_for_policy(policy_id)
        names: list[str] = []
        for link in links:
            issuer = self.policy_repo.get_issuer_by_id(link.issuer_id)
            if issuer is not None:
                names.append(issuer.canonical_name)
        return names

    def _get_classification_labels(
        self, policy_id: str, classification_type: str
    ) -> list[str]:
        """Get classification labels for a policy by type."""
        classifications = self.policy_repo.get_classifications_for_policy(policy_id)
        return [
            c.classification_label
            for c in classifications
            if c.classification_type == classification_type
        ]
