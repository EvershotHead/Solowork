"""Phase 2 Policy Intelligence tables

Revision ID: phase2_policy_intelligence
Revises: None
Create Date: 2026-06-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSON

# revision identifiers, used by Alembic.
revision: str = "phase2_policy_intelligence"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. policy_profiles
    op.create_table(
        "policy_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("policy_id", sa.String(), unique=True, nullable=False),
        sa.Column("document_id", sa.String(), sa.ForeignKey("documents.document_id"), nullable=False),
        sa.Column("current_version_id", sa.String(), nullable=True),
        sa.Column("source_id", sa.String(), nullable=True),
        sa.Column("source_external_id", sa.String(), nullable=True),
        sa.Column("policy_title", sa.String(), nullable=False),
        sa.Column("short_title", sa.String(), nullable=True),
        sa.Column("document_number", sa.String(), nullable=True),
        sa.Column("document_type", sa.String(), server_default="unknown", nullable=False),
        sa.Column("legal_level", sa.String(), server_default="unknown", nullable=False),
        sa.Column("validity_status", sa.String(), server_default="unknown", nullable=False),
        sa.Column("policy_orientation", sa.String(), server_default="unknown", nullable=False),
        sa.Column("policy_intensity_score", sa.Float(), nullable=True),
        sa.Column("policy_intensity_version", sa.String(), nullable=True),
        sa.Column("primary_issuer_id", sa.String(), nullable=True),
        sa.Column("publish_date", sa.Date(), nullable=True),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("repeal_date", sa.Date(), nullable=True),
        sa.Column("geographic_scope", sa.String(), nullable=True),
        sa.Column("is_jointly_issued", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_interpretation", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_draft", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_sample", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("manual_review_status", sa.String(), server_default="unreviewed", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_profiles_policy_id", "policy_profiles", ["policy_id"], unique=True)
    op.create_index("ix_policy_profiles_document_id", "policy_profiles", ["document_id"])
    op.create_index("ix_policy_profiles_source_id", "policy_profiles", ["source_id"])
    op.create_index("ix_policy_profiles_source_external_id", "policy_profiles", ["source_external_id"])
    op.create_index("ix_policy_profiles_policy_title", "policy_profiles", ["policy_title"])
    op.create_index("ix_policy_profiles_document_number", "policy_profiles", ["document_number"])
    op.create_index("ix_policy_profiles_document_type", "policy_profiles", ["document_type"])
    op.create_index("ix_policy_profiles_legal_level", "policy_profiles", ["legal_level"])
    op.create_index("ix_policy_profiles_validity_status", "policy_profiles", ["validity_status"])
    op.create_index("ix_policy_profiles_primary_issuer_id", "policy_profiles", ["primary_issuer_id"])
    op.create_index("ix_policy_profiles_publish_date", "policy_profiles", ["publish_date"])
    op.create_index("ix_policy_profiles_effective_date", "policy_profiles", ["effective_date"])

    # 2. policy_issuers
    op.create_table(
        "policy_issuers",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("issuer_id", sa.String(), unique=True, nullable=False),
        sa.Column("canonical_name", sa.String(), nullable=False),
        sa.Column("short_name", sa.String(), nullable=True),
        sa.Column("issuer_type", sa.String(), server_default="other", nullable=False),
        sa.Column("administrative_level", sa.String(), server_default="unknown", nullable=False),
        sa.Column("parent_issuer_id", sa.String(), nullable=True),
        sa.Column("aliases_json", JSON(), nullable=True),
        sa.Column("region_code", sa.String(), nullable=True),
        sa.Column("official_url", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_issuers_issuer_id", "policy_issuers", ["issuer_id"], unique=True)
    op.create_index("ix_policy_issuers_canonical_name", "policy_issuers", ["canonical_name"])
    op.create_index("ix_policy_issuers_parent_issuer_id", "policy_issuers", ["parent_issuer_id"])

    # 3. policy_issuer_links
    op.create_table(
        "policy_issuer_links",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("policy_id", sa.String(), sa.ForeignKey("policy_profiles.policy_id"), nullable=False),
        sa.Column("issuer_id", sa.String(), sa.ForeignKey("policy_issuers.issuer_id"), nullable=False),
        sa.Column("role", sa.String(), server_default="unknown", nullable=False),
        sa.Column("order_index", sa.Integer(), server_default="0", nullable=False),
        sa.Column("evidence_id", sa.String(), nullable=True),
        sa.Column("confidence", sa.Float(), server_default="1.0", nullable=False),
        sa.Column("extraction_method", sa.String(), server_default="rule", nullable=False),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_policy_issuer_links_policy_id", "policy_issuer_links", ["policy_id"])
    op.create_index("ix_policy_issuer_links_issuer_id", "policy_issuer_links", ["issuer_id"])

    # 4. policy_classifications
    op.create_table(
        "policy_classifications",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("classification_id", sa.String(), unique=True, nullable=False),
        sa.Column("policy_id", sa.String(), sa.ForeignKey("policy_profiles.policy_id"), nullable=False),
        sa.Column("classification_type", sa.String(), nullable=False),
        sa.Column("classification_code", sa.String(), nullable=False),
        sa.Column("classification_label", sa.String(), nullable=False),
        sa.Column("confidence", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("score", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("extraction_method", sa.String(), server_default="rule", nullable=False),
        sa.Column("evidence_ids_json", JSON(), nullable=True),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_classifications_classification_id", "policy_classifications", ["classification_id"], unique=True)
    op.create_index("ix_policy_classifications_policy_id", "policy_classifications", ["policy_id"])
    op.create_index("ix_policy_classifications_classification_type", "policy_classifications", ["classification_type"])
    op.create_index("ix_policy_classifications_classification_code", "policy_classifications", ["classification_code"])

    # 5. policy_relations
    op.create_table(
        "policy_relations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("relation_id", sa.String(), unique=True, nullable=False),
        sa.Column("source_policy_id", sa.String(), sa.ForeignKey("policy_profiles.policy_id"), nullable=False),
        sa.Column("target_policy_id", sa.String(), sa.ForeignKey("policy_profiles.policy_id"), nullable=True),
        sa.Column("relation_type", sa.String(), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("confidence", sa.Float(), server_default="0.5", nullable=False),
        sa.Column("evidence_ids_json", JSON(), nullable=True),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("referenced_title", sa.String(), nullable=True),
        sa.Column("referenced_document_number", sa.String(), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=True),
        sa.Column("resolution_status", sa.String(), server_default="resolved", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_relations_relation_id", "policy_relations", ["relation_id"], unique=True)
    op.create_index("ix_policy_relations_source_policy_id", "policy_relations", ["source_policy_id"])
    op.create_index("ix_policy_relations_target_policy_id", "policy_relations", ["target_policy_id"])
    op.create_index("ix_policy_relations_relation_type", "policy_relations", ["relation_type"])

    # 6. policy_extraction_runs
    op.create_table(
        "policy_extraction_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("extraction_run_id", sa.String(), unique=True, nullable=False),
        sa.Column("policy_id", sa.String(), nullable=False),
        sa.Column("version_id", sa.String(), nullable=True),
        sa.Column("extractor_name", sa.String(), nullable=False),
        sa.Column("extractor_version", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="pending", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result_summary_json", JSON(), nullable=True),
        sa.Column("warnings_json", JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_policy_extraction_runs_extraction_run_id", "policy_extraction_runs", ["extraction_run_id"], unique=True)
    op.create_index("ix_policy_extraction_runs_policy_id", "policy_extraction_runs", ["policy_id"])

    # 7. policy_intensity_results
    op.create_table(
        "policy_intensity_results",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("intensity_result_id", sa.String(), unique=True, nullable=False),
        sa.Column("policy_id", sa.String(), nullable=False),
        sa.Column("version_id", sa.String(), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("score_version", sa.String(), nullable=False),
        sa.Column("feature_values_json", JSON(), nullable=False),
        sa.Column("explanation_json", JSON(), nullable=True),
        sa.Column("evidence_ids_json", JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_policy_intensity_results_intensity_result_id", "policy_intensity_results", ["intensity_result_id"], unique=True)
    op.create_index("ix_policy_intensity_results_policy_id", "policy_intensity_results", ["policy_id"])

    # 8. policy_comparisons
    op.create_table(
        "policy_comparisons",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("comparison_id", sa.String(), unique=True, nullable=False),
        sa.Column("left_policy_id", sa.String(), nullable=False),
        sa.Column("right_policy_id", sa.String(), nullable=False),
        sa.Column("left_version_id", sa.String(), nullable=True),
        sa.Column("right_version_id", sa.String(), nullable=True),
        sa.Column("comparison_type", sa.String(), server_default="manual", nullable=False),
        sa.Column("summary_json", JSON(), nullable=True),
        sa.Column("diff_path", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_comparisons_comparison_id", "policy_comparisons", ["comparison_id"], unique=True)
    op.create_index("ix_policy_comparisons_left_policy_id", "policy_comparisons", ["left_policy_id"])
    op.create_index("ix_policy_comparisons_right_policy_id", "policy_comparisons", ["right_policy_id"])

    # 9. policy_source_sync_runs
    op.create_table(
        "policy_source_sync_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("sync_run_id", sa.String(), unique=True, nullable=False),
        sa.Column("source_id", sa.String(), nullable=False),
        sa.Column("adapter_name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="pending", nullable=False),
        sa.Column("triggered_by", sa.String(), server_default="manual", nullable=False),
        sa.Column("date_from", sa.Date(), nullable=True),
        sa.Column("date_to", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("discovered_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("duplicate_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("failed_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("attachment_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("cursor_before_json", JSON(), nullable=True),
        sa.Column("cursor_after_json", JSON(), nullable=True),
        sa.Column("warnings_json", JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_source_sync_runs_sync_run_id", "policy_source_sync_runs", ["sync_run_id"], unique=True)
    op.create_index("ix_policy_source_sync_runs_source_id", "policy_source_sync_runs", ["source_id"])
    op.create_index("ix_policy_source_sync_runs_status", "policy_source_sync_runs", ["status"])

    # 10. policy_source_cursors
    op.create_table(
        "policy_source_cursors",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", sa.String(), unique=True, nullable=False),
        sa.Column("adapter_name", sa.String(), nullable=False),
        sa.Column("cursor_json", JSON(), nullable=True),
        sa.Column("last_successful_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_discovered_publish_date", sa.Date(), nullable=True),
        sa.Column("last_external_id", sa.String(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_policy_source_cursors_source_id", "policy_source_cursors", ["source_id"], unique=True)

    # 11. policy_discovered_items
    op.create_table(
        "policy_discovered_items",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("discovery_id", sa.String(), unique=True, nullable=False),
        sa.Column("sync_run_id", sa.String(), nullable=False),
        sa.Column("source_id", sa.String(), nullable=False),
        sa.Column("source_external_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("detail_url", sa.String(), nullable=True),
        sa.Column("publish_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(), server_default="discovered", nullable=False),
        sa.Column("document_id", sa.String(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("metadata_json", JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_policy_discovered_items_discovery_id", "policy_discovered_items", ["discovery_id"], unique=True)
    op.create_index("ix_policy_discovered_items_sync_run_id", "policy_discovered_items", ["sync_run_id"])
    op.create_index("ix_policy_discovered_items_source_id", "policy_discovered_items", ["source_id"])
    op.create_index("ix_policy_discovered_items_source_external_id", "policy_discovered_items", ["source_external_id"])

    # 12. policy_attachments
    op.create_table(
        "policy_attachments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("attachment_id", sa.String(), unique=True, nullable=False),
        sa.Column("document_id", sa.String(), nullable=False),
        sa.Column("version_id", sa.String(), nullable=True),
        sa.Column("source_url", sa.String(), nullable=True),
        sa.Column("file_name", sa.String(), nullable=True),
        sa.Column("mime_type", sa.String(), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("file_hash", sa.String(), nullable=True),
        sa.Column("storage_path", sa.String(), nullable=True),
        sa.Column("attachment_type", sa.String(), server_default="unknown", nullable=False),
        sa.Column("processing_status", sa.String(), server_default="pending", nullable=False),
        sa.Column("parent_attachment_id", sa.String(), nullable=True),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("metadata_json", JSON(), nullable=True),
    )
    op.create_index("ix_policy_attachments_attachment_id", "policy_attachments", ["attachment_id"], unique=True)
    op.create_index("ix_policy_attachments_document_id", "policy_attachments", ["document_id"])


def downgrade() -> None:
    # Drop tables in reverse order of creation to respect FK dependencies
    op.drop_table("policy_attachments")
    op.drop_table("policy_discovered_items")
    op.drop_table("policy_source_cursors")
    op.drop_table("policy_source_sync_runs")
    op.drop_table("policy_comparisons")
    op.drop_table("policy_intensity_results")
    op.drop_table("policy_extraction_runs")
    op.drop_table("policy_relations")
    op.drop_table("policy_classifications")
    op.drop_table("policy_issuer_links")
    op.drop_table("policy_issuers")
    op.drop_table("policy_profiles")
