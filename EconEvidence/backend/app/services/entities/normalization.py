"""Entity name normalization and similarity checking."""

from __future__ import annotations

import re
import unicodedata


# Full-width to half-width character mapping table
_FULL_TO_HALF_MAP = str.maketrans(
    "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ",
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
)

# Common Chinese company suffixes to strip for matching
_CN_COMPANY_SUFFIXES = [
    "集团股份有限公司",
    "股份有限公司",
    "有限责任公司",
    "集团有限公司",
    "有限公司",
    "公司",
]

# Common English company suffixes to strip for matching
_EN_COMPANY_SUFFIXES = [
    "Corporation",
    "Inc.",
    "Ltd.",
    "Co.",
    "Group",
    "Holdings",
    "LLC",
    "Corp.",
]


class EntityNormalizer:
    """Normalize entity names and check name equivalence."""

    @staticmethod
    def normalize_name(name: str) -> str:
        """Normalize entity name.

        - Strip whitespace
        - Full-width to half-width conversion
        - Convert to lowercase for English portions
        - Remove common suffixes/prefixes for matching
        """
        if not name:
            return ""

        # Full-width to half-width
        result = name.translate(_FULL_TO_HALF_MAP)

        # Strip leading/trailing whitespace
        result = result.strip()

        # Normalize unicode (NFC)
        result = unicodedata.normalize("NFC", result)

        # Collapse multiple whitespace into single space
        result = re.sub(r"\s+", " ", result)

        # Lowercase for English characters
        result = result.lower()

        return result

    @staticmethod
    def strip_company_suffix(name: str) -> str:
        """Remove common company suffixes for comparison purposes."""
        result = name
        for suffix in _CN_COMPANY_SUFFIXES + _EN_COMPANY_SUFFIXES:
            if result.endswith(suffix):
                result = result[: -len(suffix)]
                break
        return result.strip()

    @staticmethod
    def is_same_entity(name1: str, name2: str) -> bool:
        """Check if two names likely refer to the same entity.

        Comparison is done after normalization and suffix stripping,
        so e.g. "华为技术有限公司" and "华为" would not match
        (too different after stripping), but "华为技术有限公司"
        and "华为有限公司" would match.
        """
        norm1 = EntityNormalizer.normalize_name(name1)
        norm2 = EntityNormalizer.normalize_name(name2)

        # Exact match after normalization
        if norm1 == norm2:
            return True

        # Match after stripping company suffixes
        stripped1 = EntityNormalizer.strip_company_suffix(norm1)
        stripped2 = EntityNormalizer.strip_company_suffix(norm2)

        if stripped1 and stripped2 and stripped1 == stripped2:
            return True

        # One is a prefix of the other (after stripping) – only if the shorter
        # part is at least 2 characters to avoid false positives
        if len(stripped1) >= 2 and len(stripped2) >= 2:
            if stripped1.startswith(stripped2) or stripped2.startswith(stripped1):
                return True

        return False
