"""PolicyDocumentTypeExtractor – extract document type and legal level from title and clues."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Document type mapping ─────────────────────────────────────────────────

_TITLE_SUFFIX_MAP: list[tuple[str, str, str, float]] = [
    # (regex_pattern, document_type, legal_level, confidence)
    (r"法$", "law", "law", 0.95),
    (r"条例$", "regulation", "administrative_regulation", 0.90),
    (r"规定$", "provision", "department_normative_document", 0.85),
    (r"办法$", "measure", "department_normative_document", 0.85),
    (r"意见$", "opinion", "department_normative_document", 0.85),
    (r"通知$", "notice", "department_normative_document", 0.85),
    (r"规划$", "plan", "department_normative_document", 0.85),
    (r"指南$", "guideline", "department_normative_document", 0.80),
    (r"公告$", "announcement", "department_normative_document", 0.80),
    (r"决定$", "decision", "administrative_regulation", 0.85),
    (r"批复$", "reply", "department_normative_document", 0.85),
    (r"解释$", "interpretation", "department_normative_document", 0.80),
    (r"征求意见稿$", "draft", "department_normative_document", 0.90),
    (r"白皮书$", "white_paper", "department_normative_document", 0.85),
    (r"工作报告$", "work_report", "department_normative_document", 0.85),
    (r"通告$", "notice", "department_normative_document", 0.80),
    (r"通报$", "bulletin", "department_normative_document", 0.80),
    (r"令$", "order", "administrative_regulation", 0.90),
    (r"标准$", "standard", "department_normative_document", 0.80),
    (r"方案$", "scheme", "department_normative_document", 0.80),
    (r"细则$", "detailed_rule", "department_normative_document", 0.85),
    (r"纲要$", "outline", "department_normative_document", 0.85),
]

# Document number prefix → legal level hints
_DOC_NUM_LEGAL_LEVEL_MAP: dict[str, str] = {
    "国发": "state_council_document",
    "国办发": "state_council_office_document",
    "国务院令": "administrative_regulation",
    "主席令": "law",
}


class PolicyDocumentTypeExtractor:
    """Extract document type and legal level from title suffix and other clues.

    Title keywords: 法, 条例, 规定, 办法, 意见, 通知, 规划, 指南, 公告,
    决定, 批复, 解释, 征求意见稿, 白皮书, 工作报告
    """

    def extract(
        self,
        title: str,
        document_number: str | None = None,
        issuer_type: str | None = None,
    ) -> dict:
        """Extract document type and legal level.

        Returns a dict with document_type, legal_level, confidence,
        evidence_text, extraction_method.
        """
        # 1. Title suffix matching
        for pattern, doc_type, legal_level, confidence in _TITLE_SUFFIX_MAP:
            if re.search(pattern, title):
                # Adjust legal level based on issuer type
                adjusted_level = self._adjust_legal_level(
                    legal_level, issuer_type, document_number
                )
                return {
                    "document_type": doc_type,
                    "legal_level": adjusted_level,
                    "confidence": confidence,
                    "evidence_text": title[-10:] if len(title) > 10 else title,
                    "extraction_method": "title_suffix",
                }

        # 2. Document number prefix hints
        if document_number:
            for prefix, legal_level in _DOC_NUM_LEGAL_LEVEL_MAP.items():
                if document_number.startswith(prefix):
                    return {
                        "document_type": self._infer_type_from_legal_level(legal_level),
                        "legal_level": legal_level,
                        "confidence": 0.75,
                        "evidence_text": document_number,
                        "extraction_method": "document_number_prefix",
                    }

        # 3. Issuer type hints
        if issuer_type == "central_government":
            return {
                "document_type": "notice",
                "legal_level": "department_normative_document",
                "confidence": 0.5,
                "evidence_text": title[:30],
                "extraction_method": "issuer_type_fallback",
            }

        # 4. Default
        return {
            "document_type": "unknown",
            "legal_level": "unknown",
            "confidence": 0.3,
            "evidence_text": title[:30],
            "extraction_method": "default",
        }

    # ── Helpers ────────────────────────────────────────────────────────────

    def _adjust_legal_level(
        self,
        base_level: str,
        issuer_type: str | None,
        document_number: str | None,
    ) -> str:
        """Adjust legal level based on issuer type and document number."""
        # Laws and administrative regulations are fixed regardless of issuer
        if base_level in ("law", "administrative_regulation"):
            return base_level

        # State council documents get higher legal level
        if issuer_type == "central_government":
            if document_number and any(
                document_number.startswith(p) for p in ("国发", "国办发")
            ):
                return "state_council_document"

        return base_level

    def _infer_type_from_legal_level(self, legal_level: str) -> str:
        """Infer a document type from a legal level."""
        mapping = {
            "law": "law",
            "administrative_regulation": "regulation",
            "state_council_document": "notice",
            "state_council_office_document": "notice",
            "department_normative_document": "notice",
        }
        return mapping.get(legal_level, "unknown")
