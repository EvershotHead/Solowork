"""PolicyMetadataExtractor – orchestrates all extraction services."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.policy_repository import PolicyRepository
from app.services.policy.extraction.date_extractor import PolicyDateExtractor
from app.services.policy.extraction.document_number_extractor import PolicyDocumentNumberExtractor
from app.services.policy.extraction.document_type_extractor import PolicyDocumentTypeExtractor
from app.services.policy.extraction.issuer_extractor import PolicyIssuerExtractor
from app.services.policy.extraction.validity_extractor import PolicyValidityService

logger = logging.getLogger(__name__)


class PolicyMetadataExtractor:
    """Orchestrate all extraction services and return combined results.

    Runs each extractor in sequence and merges the outputs into a single
    result dict suitable for populating a ``PolicyProfile`` and related
    records.
    """

    def __init__(self, session: Session, policy_repo: PolicyRepository) -> None:
        self.issuer_extractor = PolicyIssuerExtractor(session, policy_repo)
        self.document_number_extractor = PolicyDocumentNumberExtractor()
        self.date_extractor = PolicyDateExtractor()
        self.document_type_extractor = PolicyDocumentTypeExtractor()
        self.validity_service = PolicyValidityService()

    def extract_all(
        self,
        text: str,
        title: str,
        html_content: str | None = None,
        metadata: dict | None = None,
    ) -> dict[str, Any]:
        """Run all extractors and return combined results.

        Returns a dict with keys:
        - issuers: list[dict]
        - document_number: dict | None
        - dates: list[dict]
        - document_type: dict
        - validity: dict
        """
        metadata = metadata or {}

        # 1. Issuers
        issuers = self.issuer_extractor.extract_issuers(text, title, metadata)

        # 2. Document number
        document_number = self.document_number_extractor.extract(text, title)

        # 3. Dates
        dates = self.date_extractor.extract_dates(text, title, metadata)

        # 4. Document type (depends on issuer_type and document_number)
        primary_issuer_type = None
        if issuers:
            primary_issuer_type = issuers[0].get("issuer_type")

        doc_num_str = document_number.get("normalized") if document_number else None
        document_type = self.document_type_extractor.extract(
            title=title,
            document_number=doc_num_str,
            issuer_type=primary_issuer_type,
        )

        # 5. Validity (depends on dates)
        validity = self.validity_service.determine_validity(
            title=title,
            text=text,
            dates=dates,
        )

        return {
            "issuers": issuers,
            "document_number": document_number,
            "dates": dates,
            "document_type": document_type,
            "validity": validity,
        }
