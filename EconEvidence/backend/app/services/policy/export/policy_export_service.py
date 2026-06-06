"""PolicyExportService – export policies in JSON or CSV format."""

from __future__ import annotations

import csv
import io
import json
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.policy import (
    PolicyClassification,
    PolicyIssuerLink,
    PolicyProfile,
    PolicyRelation,
)
from app.repositories.policy_repository import PolicyRepository

logger = logging.getLogger(__name__)


class PolicyExportService:
    """Export policies in JSON or CSV format.

    Supports filtered export with optional evidence inclusion.
    """

    def __init__(self, session: Session, policy_repo: PolicyRepository) -> None:
        self.session = session
        self.policy_repo = policy_repo

    def export_policies(
        self,
        format: str,
        filters: dict,
        include_evidence: bool = False,
    ) -> dict:
        """Export policies in JSON or CSV format.

        Returns:
        {
            "content": str,  # JSON string or CSV string
            "format": "json" | "csv",
            "record_count": 10,
            "generated_at": "2026-06-01T00:00:00",
            "taxonomy_version": "v1",
            "extractor_version": "v1"
        }
        """
        # Fetch policies using filters
        policies, _ = self.policy_repo.list_policies(
            query=filters.get("query"),
            issuer_id=filters.get("issuer_id"),
            document_type=filters.get("document_type"),
            legal_level=filters.get("legal_level"),
            validity_status=filters.get("validity_status"),
            orientation=filters.get("orientation"),
            topic_codes=filters.get("topic_codes"),
            tool_codes=filters.get("tool_codes"),
            industry_codes=filters.get("industry_codes"),
            region_codes=filters.get("region_codes"),
            publish_date_from=filters.get("publish_date_from"),
            publish_date_to=filters.get("publish_date_to"),
            effective_date_from=filters.get("effective_date_from"),
            effective_date_to=filters.get("effective_date_to"),
            manual_review_status=filters.get("manual_review_status"),
            source_id=filters.get("source_id"),
            is_sample=filters.get("is_sample"),
            page=1,
            page_size=10000,  # Export all matching records
        )

        # Generate export content
        if format == "csv":
            content = self._export_csv(policies, include_evidence)
        else:
            content = self._export_json(policies, include_evidence)

        generated_at = datetime.now(timezone.utc).isoformat()

        return {
            "content": content,
            "format": format,
            "record_count": len(policies),
            "generated_at": generated_at,
            "taxonomy_version": "v1",
            "extractor_version": "v1",
        }

    def _export_json(self, policies: list[PolicyProfile], include_evidence: bool) -> str:
        """Export policies as a JSON string.

        Each policy includes its basic profile data plus optional related data.
        """
        export_data: list[dict] = []

        for policy in policies:
            record = self._policy_to_dict(policy)

            if include_evidence:
                record["classifications"] = self._get_classifications(policy.policy_id)
                record["relations"] = self._get_relations(policy.policy_id)
                record["issuers"] = self._get_issuers(policy.policy_id)

            export_data.append(record)

        return json.dumps(export_data, ensure_ascii=False, indent=2, default=_json_serializer)

    def _export_csv(self, policies: list[PolicyProfile], include_evidence: bool) -> str:
        """Export policies as a CSV string."""
        output = io.StringIO()

        # Base columns
        base_columns = [
            "policy_id", "policy_title", "short_title", "document_number",
            "document_type", "legal_level", "validity_status", "policy_orientation",
            "policy_intensity_score", "primary_issuer_id",
            "publish_date", "issue_date", "effective_date", "expiry_date", "repeal_date",
            "geographic_scope", "is_jointly_issued", "is_interpretation", "is_draft",
            "manual_review_status", "source_id",
        ]

        extra_columns: list[str] = []
        if include_evidence:
            extra_columns = ["topics", "tools", "industries", "issuer_names"]

        columns = base_columns + extra_columns
        writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()

        for policy in policies:
            row = self._policy_to_dict(policy)

            if include_evidence:
                classifications = self.policy_repo.get_classifications_for_policy(
                    policy.policy_id
                )
                row["topics"] = "; ".join(
                    c.classification_label
                    for c in classifications
                    if c.classification_type == "topic"
                )
                row["tools"] = "; ".join(
                    c.classification_label
                    for c in classifications
                    if c.classification_type == "tool"
                )
                row["industries"] = "; ".join(
                    c.classification_label
                    for c in classifications
                    if c.classification_type == "industry"
                )

                issuer_links = self.policy_repo.get_issuers_for_policy(policy.policy_id)
                issuer_names: list[str] = []
                for link in issuer_links:
                    issuer = self.policy_repo.get_issuer_by_id(link.issuer_id)
                    if issuer is not None:
                        issuer_names.append(issuer.canonical_name)
                row["issuer_names"] = "; ".join(issuer_names)

            # Flatten for CSV: convert lists/dicts to string representations
            flat_row: dict = {}
            for col in columns:
                val = row.get(col, "")
                if isinstance(val, list):
                    val = "; ".join(str(v) for v in val)
                elif isinstance(val, dict):
                    val = json.dumps(val, ensure_ascii=False)
                elif val is None:
                    val = ""
                flat_row[col] = val

            writer.writerow(flat_row)

        return output.getvalue()

    # ── Helpers ────────────────────────────────────────────────────────────

    def _policy_to_dict(self, policy: PolicyProfile) -> dict:
        """Convert a PolicyProfile ORM object to a plain dict."""
        return {
            "policy_id": policy.policy_id,
            "document_id": policy.document_id,
            "policy_title": policy.policy_title,
            "short_title": policy.short_title,
            "document_number": policy.document_number,
            "document_type": policy.document_type,
            "legal_level": policy.legal_level,
            "validity_status": policy.validity_status,
            "policy_orientation": policy.policy_orientation,
            "policy_intensity_score": policy.policy_intensity_score,
            "primary_issuer_id": policy.primary_issuer_id,
            "publish_date": policy.publish_date,
            "issue_date": policy.issue_date,
            "effective_date": policy.effective_date,
            "expiry_date": policy.expiry_date,
            "repeal_date": policy.repeal_date,
            "geographic_scope": policy.geographic_scope,
            "is_jointly_issued": policy.is_jointly_issued,
            "is_interpretation": policy.is_interpretation,
            "is_draft": policy.is_draft,
            "is_sample": policy.is_sample,
            "manual_review_status": policy.manual_review_status,
            "source_id": policy.source_id,
            "source_external_id": policy.source_external_id,
            "created_at": policy.created_at,
            "updated_at": policy.updated_at,
        }

    def _get_classifications(self, policy_id: str) -> list[dict]:
        """Get classification dicts for a policy."""
        classifications = self.policy_repo.get_classifications_for_policy(policy_id)
        return [
            {
                "classification_type": c.classification_type,
                "classification_code": c.classification_code,
                "classification_label": c.classification_label,
                "confidence": c.confidence,
                "extraction_method": c.extraction_method,
                "verified": c.verified,
            }
            for c in classifications
        ]

    def _get_relations(self, policy_id: str) -> list[dict]:
        """Get relation dicts for a policy."""
        relations = self.policy_repo.get_relations_for_policy(policy_id)
        return [
            {
                "relation_id": r.relation_id,
                "relation_type": r.relation_type,
                "target_policy_id": r.target_policy_id,
                "referenced_title": r.referenced_title,
                "referenced_document_number": r.referenced_document_number,
                "confidence": r.confidence,
                "resolution_status": r.resolution_status,
                "verified": r.verified,
            }
            for r in relations
        ]

    def _get_issuers(self, policy_id: str) -> list[dict]:
        """Get issuer dicts for a policy."""
        links = self.policy_repo.get_issuers_for_policy(policy_id)
        result: list[dict] = []
        for link in links:
            issuer = self.policy_repo.get_issuer_by_id(link.issuer_id)
            result.append({
                "issuer_id": link.issuer_id,
                "canonical_name": issuer.canonical_name if issuer else None,
                "short_name": issuer.short_name if issuer else None,
                "role": link.role,
                "confidence": link.confidence,
            })
        return result


def _json_serializer(obj):
    """Custom JSON serializer for date/datetime objects."""
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
