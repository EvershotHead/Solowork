"""Dictionary-based entity extractor – find entities using dictionaries and rule patterns."""

from __future__ import annotations

import re

from pydantic import BaseModel

from app.services.entities.dictionary import DictionaryEntry, EntityDictionary


class ExtractedMention(BaseModel):
    """A single entity mention extracted from text."""

    mention_text: str
    entity_type: str
    normalized_name: str
    confidence: float
    extraction_method: str = "dictionary"
    char_start: int | None = None
    char_end: int | None = None
    metadata: dict = {}


# ── Compiled patterns ───────────────────────────────────────────────────

# Chinese company suffixes – longest first to prefer longer matches
_CN_SUFFIXES = [
    "集团股份有限公司",
    "股份有限公司",
    "有限责任公司",
    "集团有限公司",
    "有限公司",
]

# English company suffixes
_EN_SUFFIXES = [
    "Corporation",
    "Inc.",
    "Ltd.",
    "Co.",
    "Group",
    "Holdings",
    "LLC",
    "Corp.",
]

# Build a single regex for Chinese company names
_CN_SUFFIX_PATTERN = "|".join(re.escape(s) for s in _CN_SUFFIXES)
_CN_COMPANY_RE = re.compile(
    rf"(?P<prefix>.{{2,20}}?)(?P<suffix>{_CN_SUFFIX_PATTERN})"
)

# Build a single regex for English company names
_EN_SUFFIX_PATTERN = "|".join(re.escape(s) for s in _EN_SUFFIXES)
_EN_COMPANY_RE = re.compile(
    rf"(?P<prefix>[A-Za-z][A-Za-z\s&'.\-]{{1,40}}?)(?P<suffix>{_EN_SUFFIX_PATTERN})"
)

# Stock code pattern: 6 digits followed by .SZ / .SH / .BJ
_STOCK_CODE_RE = re.compile(r"(?<!\d)(?P<code>\d{6})\.(?P<exchange>SZ|SH|BJ)(?!\d)")


class DictionaryEntityExtractor:
    """Extract entities from text using dictionary matching and rule patterns."""

    def __init__(self, dictionary: EntityDictionary) -> None:
        self.dictionary = dictionary
        self._cn_suffixes: list[str] = _CN_SUFFIXES
        self._en_suffixes: list[str] = _EN_SUFFIXES

    # ── Public API ──────────────────────────────────────────────────────

    def extract(self, text: str) -> list[ExtractedMention]:
        """Extract entities from text using dictionary matching and rules.

        Steps:
        1. Dictionary matching – find all dictionary entries and aliases in text
        2. Company suffix rule – match patterns like "XX有限公司", "XX Corporation"
        3. Stock code rule – match 6-digit codes with .SZ/.SH/.BJ
        4. Government agency rule – matched via dictionary (step 1)
        5. Country/region rule – matched via dictionary (step 1)
        6. Academic concept rule – matched via dictionary (step 1)

        Deduplicate overlapping matches (prefer longer matches).
        Sort by char_start.
        """
        mentions: list[ExtractedMention] = []

        # Step 1: Dictionary matching
        mentions.extend(self._match_dictionary(text))

        # Step 2: Company suffix patterns
        mentions.extend(self._match_company_suffixes(text))

        # Step 3: Stock code patterns
        mentions.extend(self._match_stock_codes(text))

        # Deduplicate overlapping mentions, preferring longer matches
        mentions = self._deduplicate(mentions)

        # Sort by position
        mentions.sort(key=lambda m: (m.char_start if m.char_start is not None else 0))

        return mentions

    # ── Dictionary matching ─────────────────────────────────────────────

    def _match_dictionary(self, text: str) -> list[ExtractedMention]:
        """Find all dictionary entries in text."""
        mentions: list[ExtractedMention] = []

        for entry in self.dictionary.entries:
            # Check main name
            self._find_occurrences(text, entry.name, entry, mentions)

            # Check aliases
            for alias in entry.aliases:
                self._find_occurrences(text, alias, entry, mentions)

        return mentions

    @staticmethod
    def _find_occurrences(
        text: str,
        term: str,
        entry: DictionaryEntry,
        mentions: list[ExtractedMention],
    ) -> None:
        """Find all occurrences of *term* in *text* and append mentions."""
        # We need a local import to avoid circular reference at module level;
        # the type is already available via the closure from _match_dictionary.
        start = 0
        lower_text = text.lower()
        lower_term = term.lower()
        term_len = len(term)

        while True:
            idx = lower_text.find(lower_term, start)
            if idx == -1:
                break

            # Use the actual text slice (preserving original casing)
            actual_text = text[idx : idx + term_len]

            # Confidence: exact name match = 1.0, alias match = 0.9
            confidence = 1.0 if term == entry.name else 0.9

            mentions.append(
                ExtractedMention(
                    mention_text=actual_text,
                    entity_type=entry.entity_type,
                    normalized_name=entry.normalized_name,
                    confidence=confidence,
                    extraction_method="dictionary",
                    char_start=idx,
                    char_end=idx + term_len,
                )
            )
            start = idx + 1  # allow overlapping finds for short terms

    # ── Company suffix matching ─────────────────────────────────────────

    def _match_company_suffixes(self, text: str) -> list[ExtractedMention]:
        """Match company name patterns with suffixes."""
        mentions: list[ExtractedMention] = []

        # Chinese company names
        for match in _CN_COMPANY_RE.finditer(text):
            full_text = match.group(0)
            mentions.append(
                ExtractedMention(
                    mention_text=full_text,
                    entity_type="company",
                    normalized_name=full_text,
                    confidence=0.85,
                    extraction_method="company_suffix_rule",
                    char_start=match.start(),
                    char_end=match.end(),
                )
            )

        # English company names
        for match in _EN_COMPANY_RE.finditer(text):
            full_text = match.group(0).strip()
            mentions.append(
                ExtractedMention(
                    mention_text=full_text,
                    entity_type="company",
                    normalized_name=full_text,
                    confidence=0.85,
                    extraction_method="company_suffix_rule",
                    char_start=match.start(),
                    char_end=match.end(),
                )
            )

        return mentions

    # ── Stock code matching ─────────────────────────────────────────────

    def _match_stock_codes(self, text: str) -> list[ExtractedMention]:
        """Match stock code patterns like 000001.SZ, 600519.SH."""
        mentions: list[ExtractedMention] = []

        for match in _STOCK_CODE_RE.finditer(text):
            code = match.group("code")
            exchange = match.group("exchange")
            full_text = match.group(0)

            # Determine market based on first digit
            if exchange == "SH":
                market = "上海证券交易所"
            elif exchange == "SZ":
                market = "深圳证券交易所"
            else:
                market = "北京证券交易所"

            mentions.append(
                ExtractedMention(
                    mention_text=full_text,
                    entity_type="stock_code",
                    normalized_name=full_text,
                    confidence=0.95,
                    extraction_method="stock_code_rule",
                    char_start=match.start(),
                    char_end=match.end(),
                    metadata={"code": code, "exchange": exchange, "market": market},
                )
            )

        return mentions

    # ── Deduplication ───────────────────────────────────────────────────

    @staticmethod
    def _deduplicate(mentions: list[ExtractedMention]) -> list[ExtractedMention]:
        """Remove overlapping mentions, preferring longer matches."""
        if not mentions:
            return []

        # Sort by start position, then by length descending (prefer longer)
        mentions.sort(
            key=lambda m: (
                m.char_start if m.char_start is not None else 0,
                -((m.char_end or 0) - (m.char_start or 0)),
            )
        )

        result: list[ExtractedMention] = []
        for mention in mentions:
            if mention.char_start is None or mention.char_end is None:
                result.append(mention)
                continue

            # Check if this mention overlaps with any already-selected mention
            overlaps = False
            for selected in result:
                if selected.char_start is None or selected.char_end is None:
                    continue
                # Two spans overlap if one starts before the other ends
                if mention.char_start < selected.char_end and mention.char_end > selected.char_start:
                    overlaps = True
                    break

            if not overlaps:
                result.append(mention)

        return result
