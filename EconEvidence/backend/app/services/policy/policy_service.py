"""PolicyService – main orchestrator for all policy intelligence operations."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.ids import (
    CLASSIFICATION_PREFIX,
    COMPARISON_PREFIX,
    EXTRACTION_PREFIX,
    INTENSITY_PREFIX,
    POLICY_PREFIX,
    RELATION_PREFIX,
    generate_id,
)
from app.models.document import Document
from app.models.policy import (
    PolicyClassification,
    PolicyComparison,
    PolicyExtractionRun,
    PolicyIntensityResult,
    PolicyIssuerLink,
    PolicyProfile,
    PolicyRelation,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.policy_repository import PolicyRepository
from app.repositories.policy_sync_repository import PolicySyncRepository
from app.services.policy.adapters.registry import PolicyAdapterRegistry
from app.services.policy.comparison.policy_diff_service import PolicyDiffService
from app.services.policy.comparison.policy_relation_service import PolicyRelationService
from app.services.policy.discovery.incremental_sync import IncrementalPolicySyncService
from app.services.policy.extraction.classification_service import PolicyClassificationService
from app.services.policy.extraction.intensity_service import PolicyIntensityService
from app.services.policy.extraction.metadata_extractor import PolicyMetadataExtractor
from app.services.policy.extraction.orientation_service import PolicyOrientationService
from app.services.policy.export.policy_export_service import PolicyExportService
from app.services.policy.timeline.policy_timeline_service import PolicyTimelineService

logger = logging.getLogger(__name__)


class PolicyService:
    """Main service that orchestrates all policy operations.

    Provides a unified API for:
    - Creating policies from documents
    - Getting policy details with all related data
    - Listing and filtering policies
    - Running metadata extraction
    - Manual review
    - Dashboard data
    - Policy comparison
    - Timeline events
    - Policy export
    """

    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.policy_repo = PolicyRepository(session)
        self.sync_repo = PolicySyncRepository(session)
        self.doc_repo = DocumentRepository(session)
        self.metadata_extractor = PolicyMetadataExtractor(session, self.policy_repo)
        self.classification_service = PolicyClassificationService()
        self.orientation_service = PolicyOrientationService()
        self.intensity_service = PolicyIntensityService()
        self.relation_service = PolicyRelationService(session, self.policy_repo)
        self.diff_service = PolicyDiffService()
        self.timeline_service = PolicyTimelineService(session, self.policy_repo)
        self.export_service = PolicyExportService(session, self.policy_repo)
        self.adapter_registry = PolicyAdapterRegistry()
        self.sync_service = IncrementalPolicySyncService(
            session, settings, self.adapter_registry, self.policy_repo, self.sync_repo
        )

    # ── Policy CRUD ────────────────────────────────────────────────────────

    def create_policy_from_document(
        self, document_id: str, **kwargs: Any
    ) -> PolicyProfile:
        """Create a PolicyProfile from an existing Document.

        Looks up the document, creates a PolicyProfile with initial values,
        and returns the created profile.
        """
        doc = self.doc_repo.get_by_document_id(document_id)
        if doc is None:
            raise ValueError(f"文档不存在: {document_id}")

        # Check if a policy already exists for this document
        existing = self.policy_repo.get_by_document_id(document_id)
        if existing is not None:
            raise ValueError(f"文档 {document_id} 已关联政策: {existing.policy_id}")

        policy_id = kwargs.pop("policy_id", None) or generate_id(POLICY_PREFIX)

        profile = self.policy_repo.create_policy(
            policy_id=policy_id,
            document_id=document_id,
            policy_title=kwargs.pop("policy_title", None) or doc.canonical_title,
            document_type=kwargs.pop("document_type", "unknown"),
            legal_level=kwargs.pop("legal_level", "unknown"),
            validity_status=kwargs.pop("validity_status", "unknown"),
            policy_orientation=kwargs.pop("policy_orientation", "unknown"),
            publish_date=kwargs.pop("publish_date", None) or doc.publish_date,
            effective_date=kwargs.pop("effective_date", None) or doc.effective_date,
            expiry_date=kwargs.pop("expiry_date", None) or doc.expiry_date,
            document_number=kwargs.pop("document_number", None) or doc.document_number,
            source_id=kwargs.pop("source_id", None) or doc.source_id,
            current_version_id=kwargs.pop("current_version_id", None) or doc.current_version_id,
            **kwargs,
        )
        self.session.flush()

        logger.info(
            "从文档创建政策 policy_id=%s document_id=%s",
            profile.policy_id,
            document_id,
        )
        return profile

    def get_policy_detail(self, policy_id: str) -> dict:
        """Get full policy detail with all related data.

        Returns a dict with the policy profile, issuers, classifications,
        relations, intensity, and attachments.
        """
        profile = self.policy_repo.get_by_policy_id(policy_id)
        if profile is None:
            raise ValueError(f"政策不存在: {policy_id}")

        # Issuers
        issuer_links = self.policy_repo.get_issuers_for_policy(policy_id)
        issuers_data: list[dict] = []
        for link in issuer_links:
            issuer = self.policy_repo.get_issuer_by_id(link.issuer_id)
            issuers_data.append({
                "issuer_id": link.issuer_id,
                "role": link.role,
                "order_index": link.order_index,
                "confidence": link.confidence,
                "extraction_method": link.extraction_method,
                "verified": link.verified,
                "canonical_name": issuer.canonical_name if issuer else None,
                "short_name": issuer.short_name if issuer else None,
            })

        # Classifications
        classifications = self.policy_repo.get_classifications_for_policy(policy_id)
        classifications_data = [
            {
                "classification_id": c.classification_id,
                "classification_type": c.classification_type,
                "classification_code": c.classification_code,
                "classification_label": c.classification_label,
                "confidence": c.confidence,
                "score": c.score,
                "extraction_method": c.extraction_method,
                "verified": c.verified,
            }
            for c in classifications
        ]

        # Relations
        relations = self.policy_repo.get_relations_for_policy(policy_id)
        relations_data = [
            {
                "relation_id": r.relation_id,
                "source_policy_id": r.source_policy_id,
                "target_policy_id": r.target_policy_id,
                "relation_type": r.relation_type,
                "confidence": r.confidence,
                "verified": r.verified,
                "referenced_title": r.referenced_title,
                "referenced_document_number": r.referenced_document_number,
                "resolution_status": r.resolution_status,
            }
            for r in relations
        ]

        # Intensity
        intensity = self.policy_repo.get_intensity_for_policy(policy_id)
        intensity_data = None
        if intensity is not None:
            intensity_data = {
                "score": intensity.score,
                "score_version": intensity.score_version,
                "feature_values_json": intensity.feature_values_json,
                "explanation_json": intensity.explanation_json,
            }

        # Attachments
        attachments_data: list[dict] = []
        if profile.document_id:
            attachments = self.sync_repo.get_attachments_for_document(profile.document_id)
            attachments_data = [
                {
                    "attachment_id": a.attachment_id,
                    "file_name": a.file_name,
                    "mime_type": a.mime_type,
                    "file_size": a.file_size,
                    "attachment_type": a.attachment_type,
                    "processing_status": a.processing_status,
                    "source_url": a.source_url,
                }
                for a in attachments
            ]

        # Document info
        document_title = None
        source_url = None
        if profile.document_id:
            doc = self.doc_repo.get_by_document_id(profile.document_id)
            if doc is not None:
                document_title = doc.canonical_title
                source_url = doc.source_url

        return {
            "policy_id": profile.policy_id,
            "document_id": profile.document_id,
            "policy_title": profile.policy_title,
            "short_title": profile.short_title,
            "document_number": profile.document_number,
            "document_type": profile.document_type,
            "legal_level": profile.legal_level,
            "validity_status": profile.validity_status,
            "policy_orientation": profile.policy_orientation,
            "policy_intensity_score": profile.policy_intensity_score,
            "primary_issuer_id": profile.primary_issuer_id,
            "publish_date": profile.publish_date,
            "issue_date": profile.issue_date,
            "effective_date": profile.effective_date,
            "expiry_date": profile.expiry_date,
            "repeal_date": profile.repeal_date,
            "geographic_scope": profile.geographic_scope,
            "is_jointly_issued": profile.is_jointly_issued,
            "is_interpretation": profile.is_interpretation,
            "is_draft": profile.is_draft,
            "is_sample": profile.is_sample,
            "manual_review_status": profile.manual_review_status,
            "source_id": profile.source_id,
            "source_external_id": profile.source_external_id,
            "current_version_id": profile.current_version_id,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
            "issuers": issuers_data,
            "classifications": classifications_data,
            "relations": relations_data,
            "intensity": intensity_data,
            "attachments": attachments_data,
            "document_title": document_title,
            "source_url": source_url,
        }

    def list_policies(self, **filters: Any) -> tuple[list[PolicyProfile], int]:
        """List policies with filters.

        Passes all keyword arguments through to the repository's list_policies.
        Returns (items, total_count).
        """
        return self.policy_repo.list_policies(**filters)

    # ── Extraction ─────────────────────────────────────────────────────────

    def extract_policy_metadata(
        self,
        policy_id: str,
        force: bool = False,
        extractors: list[str] | None = None,
    ) -> dict:
        """Run extraction on a policy. Creates ExtractionRun.

        Args:
            policy_id: The policy to extract metadata from.
            force: If True, re-run even if previous extraction succeeded.
            extractors: List of extractor names to run. If None, runs all.

        Returns a dict with extraction results and run metadata.
        """
        profile = self.policy_repo.get_by_policy_id(policy_id)
        if profile is None:
            raise ValueError(f"政策不存在: {policy_id}")

        if extractors is None:
            extractors = [
                "metadata", "issuer", "document_number", "dates",
                "classification", "orientation", "intensity", "relations",
            ]

        # Get document text for extraction
        text = ""
        title = profile.policy_title
        if profile.document_id:
            doc = self.doc_repo.get_by_document_id(profile.document_id)
            if doc is not None:
                title = doc.canonical_title
                # Get text from the latest version's chunks
                chunks = self.doc_repo.get_chunks(profile.document_id)
                text = "\n".join(c.content for c in chunks if c.content)

        results: dict[str, Any] = {}
        started_at = datetime.now(timezone.utc)
        warnings: list[str] = []

        # Run each extractor
        for extractor_name in extractors:
            extraction_run_id = generate_id(EXTRACTION_PREFIX)
            run = self.policy_repo.create_extraction_run(
                extraction_run_id=extraction_run_id,
                policy_id=policy_id,
                version_id=profile.current_version_id,
                extractor_name=extractor_name,
                extractor_version="v1",
                status="running",
                started_at=datetime.now(timezone.utc),
            )
            self.session.flush()

            try:
                extractor_result = self._run_single_extractor(
                    extractor_name, profile, text, title
                )
                results[extractor_name] = extractor_result

                self.policy_repo.update_extraction_run(
                    extraction_run_id=extraction_run_id,
                    status="completed",
                    completed_at=datetime.now(timezone.utc),
                    result_summary_json={
                        "extractor": extractor_name,
                        "status": "completed",
                    },
                )
            except Exception as exc:
                logger.warning(
                    "提取器 %s 执行失败 policy_id=%s: %s",
                    extractor_name,
                    policy_id,
                    exc,
                )
                warnings.append(f"{extractor_name}: {exc}")
                self.policy_repo.update_extraction_run(
                    extraction_run_id=extraction_run_id,
                    status="failed",
                    completed_at=datetime.now(timezone.utc),
                    error_message=str(exc),
                )

        self.session.flush()

        return {
            "policy_id": policy_id,
            "extractors_run": extractors,
            "results": results,
            "warnings": warnings,
            "started_at": started_at.isoformat(),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

    def _run_single_extractor(
        self,
        extractor_name: str,
        profile: PolicyProfile,
        text: str,
        title: str,
    ) -> dict:
        """Run a single extractor and update the policy profile accordingly."""
        if extractor_name == "metadata":
            result = self.metadata_extractor.extract_all(text, title)
            # Apply extracted metadata to the profile
            if result.get("document_number"):
                doc_num = result["document_number"]
                if isinstance(doc_num, dict) and doc_num.get("normalized"):
                    self.policy_repo.update_policy(
                        profile.policy_id,
                        document_number=doc_num["normalized"],
                    )
            if result.get("document_type"):
                doc_type = result["document_type"]
                if isinstance(doc_type, dict) and doc_type.get("type"):
                    self.policy_repo.update_policy(
                        profile.policy_id,
                        document_type=doc_type["type"],
                    )
            if result.get("validity"):
                validity = result["validity"]
                if isinstance(validity, dict) and validity.get("status"):
                    self.policy_repo.update_policy(
                        profile.policy_id,
                        validity_status=validity["status"],
                    )
            return result

        elif extractor_name == "issuer":
            result = self.metadata_extractor.issuer_extractor.extract_issuers(
                text, title, {}
            )
            # Create issuer links
            for idx, issuer_data in enumerate(result):
                issuer_id = issuer_data.get("issuer_id")
                if issuer_id:
                    self.policy_repo.create_issuer_link(
                        policy_id=profile.policy_id,
                        issuer_id=issuer_id,
                        role=issuer_data.get("role", "unknown"),
                        order_index=idx,
                        confidence=issuer_data.get("confidence", 0.5),
                        extraction_method="rule",
                    )
                if idx == 0 and issuer_id:
                    self.policy_repo.update_policy(
                        profile.policy_id,
                        primary_issuer_id=issuer_id,
                        is_jointly_issued=len(result) > 1,
                    )
            return {"issuers": result}

        elif extractor_name == "classification":
            result = self.classification_service.classify(title, text)
            # Clear existing classifications and create new ones
            self.policy_repo.delete_classifications_for_policy(profile.policy_id)
            for cls_data in result:
                self.policy_repo.create_classification(
                    classification_id=generate_id(CLASSIFICATION_PREFIX),
                    policy_id=profile.policy_id,
                    classification_type=cls_data["classification_type"],
                    classification_code=cls_data["classification_code"],
                    classification_label=cls_data["classification_label"],
                    confidence=cls_data["confidence"],
                    score=cls_data["score"],
                    extraction_method=cls_data["extraction_method"],
                )
            return {"classifications": result}

        elif extractor_name == "orientation":
            result = self.orientation_service.determine_orientation(title, text)
            self.policy_repo.update_policy(
                profile.policy_id,
                policy_orientation=result["orientation"],
            )
            return result

        elif extractor_name == "intensity":
            result = self.intensity_service.calculate_intensity(title, text)
            # Create intensity result record
            self.policy_repo.create_intensity_result(
                intensity_result_id=generate_id(INTENSITY_PREFIX),
                policy_id=profile.policy_id,
                version_id=profile.current_version_id,
                score=result["score"],
                score_version=result["score_version"],
                feature_values_json={"features": result.get("features", [])},
                explanation_json={"explanation": result.get("explanation", "")},
            )
            self.policy_repo.update_policy(
                profile.policy_id,
                policy_intensity_score=result["score"],
                policy_intensity_version=result["score_version"],
            )
            return result

        elif extractor_name == "relations":
            result = self.relation_service.extract_relations(
                profile.policy_id, text, title
            )
            # Persist relations
            for rel_data in result:
                self.policy_repo.create_relation(
                    relation_id=generate_id(RELATION_PREFIX),
                    source_policy_id=profile.policy_id,
                    target_policy_id=rel_data.get("target_policy_id"),
                    relation_type=rel_data["relation_type"],
                    confidence=rel_data["confidence"],
                    referenced_title=rel_data.get("referenced_title"),
                    referenced_document_number=rel_data.get("referenced_document_number"),
                    raw_text=rel_data.get("raw_text"),
                    resolution_status=rel_data["resolution_status"],
                )
            return {"relations": result}

        else:
            logger.warning("未知提取器: %s", extractor_name)
            return {"error": f"未知提取器: {extractor_name}"}

    # ── Review ─────────────────────────────────────────────────────────────

    def review_policy(self, policy_id: str, review_data: dict) -> PolicyProfile:
        """Apply manual review. Override fields, confirm/reject classifications.

        Args:
            policy_id: The policy to review.
            review_data: Dict with optional fields to override and
                classification_overrides list.

        Returns the updated PolicyProfile.
        """
        profile = self.policy_repo.get_by_policy_id(policy_id)
        if profile is None:
            raise ValueError(f"政策不存在: {policy_id}")

        # Update direct fields
        updatable_fields = [
            "manual_review_status", "document_number", "document_type",
            "legal_level", "validity_status", "policy_orientation",
        ]
        update_kwargs: dict = {}
        for field in updatable_fields:
            if field in review_data and review_data[field] is not None:
                update_kwargs[field] = review_data[field]

        if update_kwargs:
            self.policy_repo.update_policy(policy_id, **update_kwargs)

        # Handle classification overrides
        classification_overrides = review_data.get("classification_overrides", [])
        for override in classification_overrides:
            classification_id = override.get("classification_id")
            action = override.get("action", "confirm")

            if classification_id and action == "reject":
                # Delete the rejected classification
                classifications = self.policy_repo.get_classifications_for_policy(policy_id)
                for cls in classifications:
                    if cls.classification_id == classification_id:
                        self.session.delete(cls)
            elif classification_id and action == "confirm":
                # Mark as verified
                classifications = self.policy_repo.get_classifications_for_policy(policy_id)
                for cls in classifications:
                    if cls.classification_id == classification_id:
                        cls.verified = True
            elif action == "add":
                # Add a new manual classification
                self.policy_repo.create_classification(
                    classification_id=generate_id(CLASSIFICATION_PREFIX),
                    policy_id=policy_id,
                    classification_type=override.get("classification_type", "topic"),
                    classification_code=override.get("classification_code", ""),
                    classification_label=override.get("classification_label", ""),
                    confidence=1.0,
                    score=1.0,
                    extraction_method="manual",
                    verified=True,
                )

        self.session.flush()

        # Refresh and return
        profile = self.policy_repo.get_by_policy_id(policy_id)
        return profile

    # ── Dashboard ──────────────────────────────────────────────────────────

    def get_dashboard(self) -> dict:
        """Get policy dashboard data.

        Returns summary statistics, recent policies, distributions, and
        monthly counts.
        """
        summary = self.policy_repo.get_dashboard_summary()

        # Recent policies (latest 10)
        recent_items, _ = self.policy_repo.list_policies(
            page=1, page_size=10, sort_by="publish_date", sort_order="desc"
        )
        recent_policies = [
            {
                "policy_id": p.policy_id,
                "policy_title": p.policy_title,
                "publish_date": p.publish_date.isoformat() if p.publish_date else None,
                "document_type": p.document_type,
                "validity_status": p.validity_status,
            }
            for p in recent_items
        ]

        # Topic distribution
        topic_dist = self._get_classification_distribution("topic")

        # Tool distribution
        tool_dist = self._get_classification_distribution("tool")

        # Issuer distribution
        issuer_dist = self._get_issuer_distribution()

        # Monthly policy counts (last 12 months)
        monthly_counts = self._get_monthly_policy_counts()

        # Recent sync runs
        sync_runs, _ = self.sync_repo.list_sync_runs(page=1, page_size=5)
        recent_syncs = [
            {
                "sync_run_id": s.sync_run_id,
                "source_id": s.source_id,
                "status": s.status,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "created_count": s.created_count,
                "failed_count": s.failed_count,
            }
            for s in sync_runs
        ]

        return {
            "summary": summary,
            "recent_policies": recent_policies,
            "topic_distribution": topic_dist,
            "tool_distribution": tool_dist,
            "issuer_distribution": issuer_dist,
            "monthly_policy_counts": monthly_counts,
            "recent_sync_runs": recent_syncs,
        }

    # ── Comparison ─────────────────────────────────────────────────────────

    def compare_policies(
        self,
        left_policy_id: str,
        right_policy_id: str,
        **kwargs: Any,
    ) -> dict:
        """Compare two policies.

        Fetches both policies, retrieves their text content, runs the diff
        service, and persists the comparison record.
        """
        left_profile = self.policy_repo.get_by_policy_id(left_policy_id)
        if left_profile is None:
            raise ValueError(f"政策不存在: {left_policy_id}")

        right_profile = self.policy_repo.get_by_policy_id(right_policy_id)
        if right_profile is None:
            raise ValueError(f"政策不存在: {right_policy_id}")

        # Get text content
        left_text = self._get_policy_text(left_profile)
        right_text = self._get_policy_text(right_profile)

        # Build metadata dicts for comparison
        left_metadata = self._policy_metadata_dict(left_profile)
        right_metadata = self._policy_metadata_dict(right_profile)

        # Run diff
        diff_result = self.diff_service.compare_policies(
            left_text, right_text, left_metadata, right_metadata
        )

        # Persist comparison record
        comparison_id = generate_id(COMPARISON_PREFIX)
        comparison = self.policy_repo.create_comparison(
            comparison_id=comparison_id,
            left_policy_id=left_policy_id,
            right_policy_id=right_policy_id,
            left_version_id=kwargs.get("left_version_id") or left_profile.current_version_id,
            right_version_id=kwargs.get("right_version_id") or right_profile.current_version_id,
            comparison_type=kwargs.get("comparison_type", "manual"),
            summary_json=diff_result,
        )
        self.session.flush()

        return {
            "comparison_id": comparison.comparison_id,
            "left_policy_id": left_policy_id,
            "right_policy_id": right_policy_id,
            "comparison_type": comparison.comparison_type,
            **diff_result,
            "created_at": comparison.created_at.isoformat(),
        }

    # ── Timeline ───────────────────────────────────────────────────────────

    def get_timeline(self, **filters: Any) -> dict:
        """Get policy timeline.

        Passes all keyword arguments through to the timeline service.
        """
        return self.timeline_service.get_timeline(**filters)

    # ── Export ─────────────────────────────────────────────────────────────

    def export_policies(
        self,
        format: str,
        filters: dict,
        include_evidence: bool = False,
    ) -> dict:
        """Export policies.

        Delegates to the export service.
        """
        return self.export_service.export_policies(format, filters, include_evidence)

    # ── Private helpers ────────────────────────────────────────────────────

    def _get_policy_text(self, profile: PolicyProfile) -> str:
        """Get the text content for a policy from its document chunks."""
        if not profile.document_id:
            return ""
        chunks = self.doc_repo.get_chunks(profile.document_id)
        return "\n".join(c.content for c in chunks if c.content)

    def _policy_metadata_dict(self, profile: PolicyProfile) -> dict:
        """Convert a policy profile to a metadata dict for comparison."""
        return {
            "document_type": profile.document_type,
            "legal_level": profile.legal_level,
            "validity_status": profile.validity_status,
            "policy_orientation": profile.policy_orientation,
            "policy_intensity_score": profile.policy_intensity_score,
            "publish_date": profile.publish_date.isoformat() if profile.publish_date else None,
            "issue_date": profile.issue_date.isoformat() if profile.issue_date else None,
            "effective_date": profile.effective_date.isoformat() if profile.effective_date else None,
            "expiry_date": profile.expiry_date.isoformat() if profile.expiry_date else None,
            "repeal_date": profile.repeal_date.isoformat() if profile.repeal_date else None,
            "geographic_scope": profile.geographic_scope,
            "is_jointly_issued": profile.is_jointly_issued,
            "is_interpretation": profile.is_interpretation,
            "is_draft": profile.is_draft,
        }

    def _get_classification_distribution(self, classification_type: str) -> list[dict]:
        """Get distribution of classifications by type."""
        stmt = (
            select(
                PolicyClassification.classification_code,
                PolicyClassification.classification_label,
                func.count().label("count"),
            )
            .where(PolicyClassification.classification_type == classification_type)
            .group_by(
                PolicyClassification.classification_code,
                PolicyClassification.classification_label,
            )
            .order_by(func.count().desc())
            .limit(20)
        )
        rows = self.session.execute(stmt).all()
        return [
            {"code": row.classification_code, "label": row.classification_label, "count": row.count}
            for row in rows
        ]

    def _get_issuer_distribution(self) -> list[dict]:
        """Get distribution of policies by issuer."""
        stmt = (
            select(
                PolicyIssuerLink.issuer_id,
                func.count().label("count"),
            )
            .group_by(PolicyIssuerLink.issuer_id)
            .order_by(func.count().desc())
            .limit(20)
        )
        rows = self.session.execute(stmt).all()
        result: list[dict] = []
        for row in rows:
            issuer = self.policy_repo.get_issuer_by_id(row.issuer_id)
            result.append({
                "issuer_id": row.issuer_id,
                "canonical_name": issuer.canonical_name if issuer else row.issuer_id,
                "count": row.count,
            })
        return result

    def _get_monthly_policy_counts(self) -> list[dict]:
        """Get monthly policy counts for the last 12 months."""
        from sqlalchemy import extract, literal_column

        stmt = (
            select(
                func.to_char(PolicyProfile.publish_date, "YYYY-MM").label("month"),
                func.count().label("count"),
            )
            .where(PolicyProfile.publish_date.isnot(None))
            .group_by(literal_column("month"))
            .order_by(literal_column("month").desc())
            .limit(12)
        )
        rows = self.session.execute(stmt).all()
        return [
            {"month": row.month, "count": row.count}
            for row in reversed(rows)
        ]
