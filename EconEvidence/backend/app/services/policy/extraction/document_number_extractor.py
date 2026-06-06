"""PolicyDocumentNumberExtractor – extract and normalize Chinese policy document numbers."""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Bracket normalization ─────────────────────────────────────────────────

_BRACKET_MAP = str.maketrans("【】［］[]", "〔〕〔〕〔〕")


def _normalize_brackets(text: str) -> str:
    """Normalize various bracket styles to the standard 〔〕."""
    return text.translate(_BRACKET_MAP)


# ── Document number patterns ──────────────────────────────────────────────

# Standard format: prefix〔year〕number号
_DOC_NUM_PATTERN = re.compile(
    r"([\u4e00-\u9fff]{2,6})"  # prefix (2-6 Chinese chars)
    r"[【\[\[〔［]"             # opening bracket (various)
    r"(\d{4})"                  # year
    r"[】\]\]〕］]"             # closing bracket (various)
    r"(\d{1,5})"                # number
    r"号"                       # suffix
)

# Announcement format: 公告YYYY年第N号
_ANNOUNCEMENT_PATTERN = re.compile(
    r"(公告)"
    r"(\d{4})"
    r"年"
    r"第"
    r"(\d{1,5})"
    r"号"
)


class PolicyDocumentNumberExtractor:
    """Extract and normalize Chinese policy document numbers.

    Supports:
    - 国发〔2026〕1号
    - 国办发〔2026〕5号
    - 发改产业〔2026〕100号
    - 财税〔2026〕10号
    - 银发〔2026〕20号
    - 公告2026年第3号

    Normalizes brackets: 【】→〔〕, ［］→〔〕
    """

    def extract(self, text: str, title: str) -> dict | None:
        """Extract and normalize a document number from text and title.

        Returns a dict with raw_text, normalized, prefix, year, number,
        confidence, evidence_text, or None if no document number is found.
        """
        combined = f"{title}\n{text}"

        # Try standard format first
        match = _DOC_NUM_PATTERN.search(combined)
        if match:
            raw_text = match.group(0)
            prefix = match.group(1)
            year = int(match.group(2))
            number = int(match.group(3))
            normalized = _normalize_brackets(raw_text)

            return {
                "raw_text": raw_text,
                "normalized": normalized,
                "prefix": prefix,
                "year": year,
                "number": number,
                "confidence": 0.95,
                "evidence_text": raw_text,
            }

        # Try announcement format
        match = _ANNOUNCEMENT_PATTERN.search(combined)
        if match:
            raw_text = match.group(0)
            prefix = match.group(1)
            year = int(match.group(2))
            number = int(match.group(3))
            normalized = _normalize_brackets(raw_text)

            return {
                "raw_text": raw_text,
                "normalized": normalized,
                "prefix": prefix,
                "year": year,
                "number": number,
                "confidence": 0.90,
                "evidence_text": raw_text,
            }

        return None
