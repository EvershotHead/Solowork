"""ProvenanceService – business logic for provenance record management."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.core.ids import PROVENANCE_PREFIX, generate_id
from app.models.provenance import ProvenanceRecord
from app.repositories.evidence_repository import EvidenceRepository

logger = logging.getLogger(__name__)


class ProvenanceService:
    """Service for creating and querying provenance records."""

    def __init__(self, session: Session) -> None:
        self.evidence_repo = EvidenceRepository(session)
        self.session = session

    # ── Create ──────────────────────────────────────────────────────────────

    def create_provenance(
        self,
        resource_type: str,
        resource_id: str,
        **kwargs: Any,
    ) -> ProvenanceRecord:
        """Create a provenance record. Auto-generate provenance_id."""
        kwargs.setdefault("provenance_id", generate_id(PROVENANCE_PREFIX))
        kwargs["resource_type"] = resource_type
        kwargs["resource_id"] = resource_id

        record = self.evidence_repo.create_provenance(**kwargs)
        logger.info(
            "Created provenance %s for %s/%s",
            record.provenance_id,
            resource_type,
            resource_id,
        )
        return record

    # ── Read ────────────────────────────────────────────────────────────────

    def get_provenance(
        self, resource_type: str, resource_id: str
    ) -> list[ProvenanceRecord]:
        """Get all provenance records for a resource."""
        return self.evidence_repo.get_provenance(resource_type, resource_id)

    # ── Chain ───────────────────────────────────────────────────────────────

    def get_provenance_chain(
        self, resource_type: str, resource_id: str
    ) -> list[dict[str, Any]]:
        """Get the full provenance chain (following parent_resource_id).

        Walks up the chain from the given resource, collecting all provenance
        records that reference it or its ancestors via ``parent_resource_id``.
        """
        chain: list[dict[str, Any]] = []
        visited: set[str] = set()
        current_resource_id = resource_id
        current_resource_type = resource_type

        while current_resource_id is not None:
            # Prevent infinite loops
            cache_key = f"{current_resource_type}/{current_resource_id}"
            if cache_key in visited:
                break
            visited.add(cache_key)

            records = self.get_provenance(current_resource_type, current_resource_id)
            parent_id: str | None = None

            for record in records:
                chain.append(
                    {
                        "provenance_id": record.provenance_id,
                        "resource_type": record.resource_type,
                        "resource_id": record.resource_id,
                        "source_id": record.source_id,
                        "source_url": record.source_url,
                        "acquired_by": record.acquired_by,
                        "acquired_at": (
                            record.acquired_at.isoformat() if record.acquired_at else None
                        ),
                        "parser_name": record.parser_name,
                        "parser_version": record.parser_version,
                        "model_name": record.model_name,
                        "prompt_version": record.prompt_version,
                        "input_hash": record.input_hash,
                        "output_hash": record.output_hash,
                        "parent_resource_id": record.parent_resource_id,
                        "operation": record.operation,
                        "created_at": (
                            record.created_at.isoformat() if record.created_at else None
                        ),
                    }
                )
                # Follow the first parent_resource_id found
                if record.parent_resource_id is not None and parent_id is None:
                    parent_id = record.parent_resource_id

            # Move up the chain
            if parent_id is not None:
                current_resource_id = parent_id
                # Parent resource type is typically the same or can be inferred
                current_resource_type = resource_type
            else:
                break

        return chain
