"""Policy repository – data access for PolicyProfile and related models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.policy import (
    PolicyClassification,
    PolicyComparison,
    PolicyExtractionRun,
    PolicyIntensityResult,
    PolicyIssuer,
    PolicyIssuerLink,
    PolicyProfile,
    PolicyRelation,
)


class PolicyRepository:
    """Repository for policy CRUD and policy-related queries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # ── PolicyProfile operations ──────────────────────────────────────────

    def get_by_policy_id(self, policy_id: str) -> PolicyProfile | None:
        """Look up a policy by its business identifier ``policy_id``."""
        stmt = select(PolicyProfile).where(PolicyProfile.policy_id == policy_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_document_id(self, document_id: str) -> PolicyProfile | None:
        """Look up a policy by its ``document_id``."""
        stmt = select(PolicyProfile).where(PolicyProfile.document_id == document_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_policies(
        self,
        *,
        query: str | None = None,
        issuer_id: str | None = None,
        document_type: str | None = None,
        legal_level: str | None = None,
        validity_status: str | None = None,
        orientation: str | None = None,
        topic_codes: list[str] | None = None,
        tool_codes: list[str] | None = None,
        industry_codes: list[str] | None = None,
        region_codes: list[str] | None = None,
        publish_date_from: Any | None = None,
        publish_date_to: Any | None = None,
        effective_date_from: Any | None = None,
        effective_date_to: Any | None = None,
        manual_review_status: str | None = None,
        source_id: str | None = None,
        is_sample: bool | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "publish_date",
        sort_order: str = "desc",
    ) -> tuple[list[PolicyProfile], int]:
        """Return a filtered, paginated list of policies and the total count."""
        base = select(PolicyProfile)

        # Text search on title
        if query is not None:
            base = base.where(PolicyProfile.policy_title.ilike(f"%{query}%"))

        # Direct column filters
        if document_type is not None:
            base = base.where(PolicyProfile.document_type == document_type)
        if legal_level is not None:
            base = base.where(PolicyProfile.legal_level == legal_level)
        if validity_status is not None:
            base = base.where(PolicyProfile.validity_status == validity_status)
        if orientation is not None:
            base = base.where(PolicyProfile.policy_orientation == orientation)
        if manual_review_status is not None:
            base = base.where(PolicyProfile.manual_review_status == manual_review_status)
        if source_id is not None:
            base = base.where(PolicyProfile.source_id == source_id)
        if is_sample is not None:
            base = base.where(PolicyProfile.is_sample.is_(is_sample))

        # Date range filters
        if publish_date_from is not None:
            base = base.where(PolicyProfile.publish_date >= publish_date_from)
        if publish_date_to is not None:
            base = base.where(PolicyProfile.publish_date <= publish_date_to)
        if effective_date_from is not None:
            base = base.where(PolicyProfile.effective_date >= effective_date_from)
        if effective_date_to is not None:
            base = base.where(PolicyProfile.effective_date <= effective_date_to)

        # Issuer filter via join
        if issuer_id is not None:
            base = base.join(
                PolicyIssuerLink,
                PolicyProfile.policy_id == PolicyIssuerLink.policy_id,
            ).where(PolicyIssuerLink.issuer_id == issuer_id)

        # Classification code filters via join
        if topic_codes or tool_codes or industry_codes:
            base = base.join(
                PolicyClassification,
                PolicyProfile.policy_id == PolicyClassification.policy_id,
            )
            if topic_codes:
                base = base.where(
                    and_(
                        PolicyClassification.classification_type == "topic",
                        PolicyClassification.classification_code.in_(topic_codes),
                    )
                )
            if tool_codes:
                base = base.where(
                    and_(
                        PolicyClassification.classification_type == "tool",
                        PolicyClassification.classification_code.in_(tool_codes),
                    )
                )
            if industry_codes:
                base = base.where(
                    and_(
                        PolicyClassification.classification_type == "industry",
                        PolicyClassification.classification_code.in_(industry_codes),
                    )
                )

        # Count
        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        # Sorting
        sort_column = getattr(PolicyProfile, sort_by, PolicyProfile.publish_date)
        if sort_order == "asc":
            base = base.order_by(sort_column.asc())
        else:
            base = base.order_by(sort_column.desc())

        # Pagination
        offset = (page - 1) * page_size
        data_stmt = base.offset(offset).limit(page_size)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    def create_policy(self, **kwargs: Any) -> PolicyProfile:
        """Create a new PolicyProfile record."""
        instance = PolicyProfile(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update_policy(self, policy_id: str, **kwargs: Any) -> PolicyProfile | None:
        """Update an existing policy by ``policy_id``. Returns None if not found."""
        instance = self.get_by_policy_id(policy_id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    # ── Issuer operations ─────────────────────────────────────────────────

    def get_issuer_by_id(self, issuer_id: str) -> PolicyIssuer | None:
        """Look up an issuer by its business identifier ``issuer_id``."""
        stmt = select(PolicyIssuer).where(PolicyIssuer.issuer_id == issuer_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def find_issuer_by_name(self, name: str) -> PolicyIssuer | None:
        """Find an issuer by canonical name or alias."""
        stmt = select(PolicyIssuer).where(PolicyIssuer.canonical_name == name)
        instance = self.session.execute(stmt).scalar_one_or_none()
        if instance is not None:
            return instance
        # Fallback: search in aliases_json (JSON array contains the name)
        stmt = select(PolicyIssuer).where(
            PolicyIssuer.aliases_json.cast(str).ilike(f'%"{name}"%')
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def create_issuer(self, **kwargs: Any) -> PolicyIssuer:
        """Create a new PolicyIssuer record."""
        instance = PolicyIssuer(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def create_issuer_link(self, **kwargs: Any) -> PolicyIssuerLink:
        """Create a new PolicyIssuerLink record."""
        instance = PolicyIssuerLink(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_issuers_for_policy(self, policy_id: str) -> list[PolicyIssuerLink]:
        """Return all issuer links for a policy, ordered by order_index."""
        stmt = (
            select(PolicyIssuerLink)
            .where(PolicyIssuerLink.policy_id == policy_id)
            .order_by(PolicyIssuerLink.order_index)
        )
        return list(self.session.execute(stmt).scalars().all())

    # ── Classification operations ─────────────────────────────────────────

    def create_classification(self, **kwargs: Any) -> PolicyClassification:
        """Create a new PolicyClassification record."""
        instance = PolicyClassification(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_classifications_for_policy(
        self, policy_id: str
    ) -> list[PolicyClassification]:
        """Return all classifications for a policy."""
        stmt = select(PolicyClassification).where(
            PolicyClassification.policy_id == policy_id
        )
        return list(self.session.execute(stmt).scalars().all())

    def delete_classifications_for_policy(
        self, policy_id: str, classification_type: str | None = None
    ) -> int:
        """Delete classifications for a policy, optionally filtered by type. Returns count deleted."""
        stmt = select(PolicyClassification).where(
            PolicyClassification.policy_id == policy_id
        )
        if classification_type is not None:
            stmt = stmt.where(
                PolicyClassification.classification_type == classification_type
            )
        instances = list(self.session.execute(stmt).scalars().all())
        count = len(instances)
        for instance in instances:
            self.session.delete(instance)
        self.session.flush()
        return count

    # ── Relation operations ───────────────────────────────────────────────

    def create_relation(self, **kwargs: Any) -> PolicyRelation:
        """Create a new PolicyRelation record."""
        instance = PolicyRelation(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_relations_for_policy(self, policy_id: str) -> list[PolicyRelation]:
        """Return all relations where the policy is the source."""
        stmt = select(PolicyRelation).where(
            PolicyRelation.source_policy_id == policy_id
        )
        return list(self.session.execute(stmt).scalars().all())

    # ── Extraction run operations ─────────────────────────────────────────

    def create_extraction_run(self, **kwargs: Any) -> PolicyExtractionRun:
        """Create a new PolicyExtractionRun record."""
        instance = PolicyExtractionRun(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update_extraction_run(
        self, extraction_run_id: str, **kwargs: Any
    ) -> PolicyExtractionRun | None:
        """Update an extraction run by ``extraction_run_id``. Returns None if not found."""
        stmt = select(PolicyExtractionRun).where(
            PolicyExtractionRun.extraction_run_id == extraction_run_id
        )
        instance = self.session.execute(stmt).scalar_one_or_none()
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    # ── Intensity operations ──────────────────────────────────────────────

    def create_intensity_result(self, **kwargs: Any) -> PolicyIntensityResult:
        """Create a new PolicyIntensityResult record."""
        instance = PolicyIntensityResult(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_intensity_for_policy(self, policy_id: str) -> PolicyIntensityResult | None:
        """Return the latest intensity result for a policy."""
        stmt = (
            select(PolicyIntensityResult)
            .where(PolicyIntensityResult.policy_id == policy_id)
            .order_by(PolicyIntensityResult.created_at.desc())
            .limit(1)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    # ── Comparison operations ─────────────────────────────────────────────

    def create_comparison(self, **kwargs: Any) -> PolicyComparison:
        """Create a new PolicyComparison record."""
        instance = PolicyComparison(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_comparison(self, comparison_id: str) -> PolicyComparison | None:
        """Look up a comparison by ``comparison_id``."""
        stmt = select(PolicyComparison).where(
            PolicyComparison.comparison_id == comparison_id
        )
        return self.session.execute(stmt).scalar_one_or_none()

    # ── Dashboard ─────────────────────────────────────────────────────────

    def get_dashboard_summary(self) -> dict:
        """Return aggregated statistics for the policy dashboard."""
        total_policies = self.session.execute(
            select(func.count()).select_from(PolicyProfile)
        ).scalar_one()

        effective_policies = self.session.execute(
            select(func.count()).select_from(PolicyProfile).where(
                PolicyProfile.validity_status == "effective"
            )
        ).scalar_one()

        draft_policies = self.session.execute(
            select(func.count()).select_from(PolicyProfile).where(
                PolicyProfile.validity_status == "draft"
            )
        ).scalar_one()

        unreviewed_policies = self.session.execute(
            select(func.count()).select_from(PolicyProfile).where(
                PolicyProfile.manual_review_status == "unreviewed"
            )
        ).scalar_one()

        jointly_issued = self.session.execute(
            select(func.count()).select_from(PolicyProfile).where(
                PolicyProfile.is_jointly_issued.is_(True)
            )
        ).scalar_one()

        return {
            "total_policies": total_policies,
            "effective_policies": effective_policies,
            "draft_policies": draft_policies,
            "unreviewed_policies": unreviewed_policies,
            "jointly_issued": jointly_issued,
        }
