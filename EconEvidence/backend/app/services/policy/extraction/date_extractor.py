"""PolicyDateExtractor – extract multiple date types from policy text."""

from __future__ import annotations

import logging
import re
from datetime import date

logger = logging.getLogger(__name__)

# ── Chinese numeral mapping ───────────────────────────────────────────────

_CN_DIGITS = {
    "〇": 0, "零": 0,
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
}

# ── Date extraction patterns ──────────────────────────────────────────────

# Arabic date: 2026年6月1日
_ARABIC_DATE_RE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")

# Chinese numeral date: 二〇二六年六月一日
_CN_YEAR_RE = re.compile(r"([〇零一二三四五六七八九]{4})年")
_CN_MONTH_RE = re.compile(r"([一二三四五六七八九十]+)月")
_CN_DAY_RE = re.compile(r"([一二三四五六七八九十]+)日")

# Effective date patterns
_EFFECTIVE_SELF_RE = re.compile(r"自发布之日起(?:施行|执行|实施|生效)")
_EFFECTIVE_DATE_RE = re.compile(r"自(\d{4})年(\d{1,2})月(\d{1,2})日起(?:施行|执行|实施|生效)")
_EFFECTIVE_CN_DATE_RE = re.compile(
    r"自([〇零一二三四五六七八九]{4})年([一二三四五六七八九十]+)月([一二三四五六七八九十]+)日起(?:施行|执行|实施|生效)"
)

# Expiry date patterns
_EXPIRY_DATE_RE = re.compile(r"有效期至(\d{4})年(\d{1,2})月(\d{1,2})日")
_EXPIRY_CN_DATE_RE = re.compile(
    r"有效期至([〇零一二三四五六七八九]{4})年([一二三四五六七八九十]+)月([一二三四五六七八九十]+)日"
)

# Repeal date patterns
_REPEAL_DATE_RE = re.compile(r"(?:自|于)(\d{4})年(\d{1,2})月(\d{1,2})日起?(?:废止|撤销|废除)")

# Comment deadline
_COMMENT_DEADLINE_RE = re.compile(r"征求意见.*?截止(?:日期|时间).*?(\d{4})年(\d{1,2})月(\d{1,2})日")


class PolicyDateExtractor:
    """Extract multiple date types from policy text.

    Date types: publish_date, issue_date, effective_date, expiry_date,
    repeal_date, comment_deadline

    Supports Arabic and Chinese numeral dates, plus derived dates
    (e.g. "自发布之日起施行" → effective_date derived from publish_date).
    """

    def extract_dates(
        self,
        text: str,
        title: str,
        metadata: dict | None = None,
    ) -> list[dict]:
        """Extract dates from text, title, and metadata.

        Returns a list of date dicts, each containing:
        - date_type, date_value, raw_text, confidence, derived, extraction_method
        """
        results: list[dict] = []
        metadata = metadata or {}
        combined = f"{title}\n{text}"

        # 1. Metadata dates (highest confidence)
        for meta_key, date_type in [
            ("publish_date", "publish_date"),
            ("issue_date", "issue_date"),
            ("effective_date", "effective_date"),
            ("expiry_date", "expiry_date"),
        ]:
            meta_val = metadata.get(meta_key)
            if meta_val:
                d = self._parse_arabic_date(str(meta_val)) if isinstance(meta_val, str) else None
                if d is None and isinstance(meta_val, str):
                    d = self._parse_chinese_date(meta_val)
                if d is not None:
                    results.append({
                        "date_type": date_type,
                        "date_value": d.isoformat(),
                        "raw_text": str(meta_val),
                        "confidence": 0.95,
                        "derived": False,
                        "extraction_method": "metadata",
                    })

        # 2. Publish date from text (first Arabic date in the document)
        publish_date = self._find_first_publish_date(combined)
        if publish_date and not any(r["date_type"] == "publish_date" for r in results):
            results.append({
                "date_type": "publish_date",
                "date_value": publish_date.isoformat(),
                "raw_text": _extract_raw_arabic_date(combined),
                "confidence": 0.85,
                "derived": False,
                "extraction_method": "regex",
            })

        # 3. Effective date – explicit
        effective_date = self._extract_effective_date(combined)
        if effective_date and not any(r["date_type"] == "effective_date" for r in results):
            results.append(effective_date)

        # 4. Effective date – derived from publish date ("自发布之日起施行")
        if not any(r["date_type"] == "effective_date" for r in results):
            derived = self._extract_derived_effective_date(combined, results)
            if derived:
                results.append(derived)

        # 5. Expiry date
        expiry = self._extract_expiry_date(combined)
        if expiry and not any(r["date_type"] == "expiry_date" for r in results):
            results.append(expiry)

        # 6. Repeal date
        repeal = self._extract_repeal_date(combined)
        if repeal and not any(r["date_type"] == "repeal_date" for r in results):
            results.append(repeal)

        # 7. Comment deadline
        comment = self._extract_comment_deadline(combined)
        if comment and not any(r["date_type"] == "comment_deadline" for r in results):
            results.append(comment)

        return results

    # ── Date parsing ───────────────────────────────────────────────────────

    def _parse_chinese_date(self, text: str) -> date | None:
        """Parse a Chinese numeral date like '二〇二六年六月一日'."""
        year_match = _CN_YEAR_RE.search(text)
        month_match = _CN_MONTH_RE.search(text)
        day_match = _CN_DAY_RE.search(text)

        if not (year_match and month_match and day_match):
            return None

        try:
            year = _cn_year_to_int(year_match.group(1))
            month = _cn_num_to_int(month_match.group(1))
            day = _cn_num_to_int(day_match.group(1))
            return date(year, month, day)
        except (ValueError, TypeError):
            return None

    def _parse_arabic_date(self, text: str) -> date | None:
        """Parse an Arabic numeral date like '2026年6月1日' or '2026-06-01'."""
        m = _ARABIC_DATE_RE.search(text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None

        # ISO format fallback
        m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text.strip())
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None

        return None

    # ── Specific date extractors ───────────────────────────────────────────

    def _find_first_publish_date(self, text: str) -> date | None:
        """Find the first Arabic date in the text as a publish date candidate."""
        m = _ARABIC_DATE_RE.search(text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None
        return None

    def _extract_effective_date(self, text: str) -> dict | None:
        """Extract an explicit effective date like '自2026年7月1日起施行'."""
        m = _EFFECTIVE_DATE_RE.search(text)
        if m:
            try:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                return {
                    "date_type": "effective_date",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.9,
                    "derived": False,
                    "extraction_method": "regex",
                }
            except ValueError:
                pass

        # Chinese numeral version
        m = _EFFECTIVE_CN_DATE_RE.search(text)
        if m:
            d = self._parse_chinese_date(m.group(0))
            if d:
                return {
                    "date_type": "effective_date",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.85,
                    "derived": False,
                    "extraction_method": "regex",
                }

        return None

    def _extract_derived_effective_date(
        self, text: str, existing_dates: list[dict]
    ) -> dict | None:
        """Derive effective date from '自发布之日起施行' + publish_date."""
        if not _EFFECTIVE_SELF_RE.search(text):
            return None

        publish = next(
            (r for r in existing_dates if r["date_type"] == "publish_date"), None
        )
        if publish is None:
            return None

        return {
            "date_type": "effective_date",
            "date_value": publish["date_value"],
            "raw_text": "自发布之日起施行",
            "confidence": 0.75,
            "derived": True,
            "extraction_method": "derived_from_publish",
        }

    def _extract_expiry_date(self, text: str) -> dict | None:
        """Extract expiry date like '有效期至2028年12月31日'."""
        m = _EXPIRY_DATE_RE.search(text)
        if m:
            try:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                return {
                    "date_type": "expiry_date",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.9,
                    "derived": False,
                    "extraction_method": "regex",
                }
            except ValueError:
                pass

        # Chinese numeral version
        m = _EXPIRY_CN_DATE_RE.search(text)
        if m:
            d = self._parse_chinese_date(m.group(0))
            if d:
                return {
                    "date_type": "expiry_date",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.85,
                    "derived": False,
                    "extraction_method": "regex",
                }

        return None

    def _extract_repeal_date(self, text: str) -> dict | None:
        """Extract repeal date."""
        m = _REPEAL_DATE_RE.search(text)
        if m:
            try:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                return {
                    "date_type": "repeal_date",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.85,
                    "derived": False,
                    "extraction_method": "regex",
                }
            except ValueError:
                pass
        return None

    def _extract_comment_deadline(self, text: str) -> dict | None:
        """Extract comment deadline for draft policies."""
        m = _COMMENT_DEADLINE_RE.search(text, re.DOTALL)
        if m:
            try:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                return {
                    "date_type": "comment_deadline",
                    "date_value": d.isoformat(),
                    "raw_text": m.group(0),
                    "confidence": 0.8,
                    "derived": False,
                    "extraction_method": "regex",
                }
            except ValueError:
                pass
        return None


# ── Helpers ────────────────────────────────────────────────────────────────

def _cn_year_to_int(year_str: str) -> int:
    """Convert a Chinese numeral year like '二〇二六' to an integer."""
    result = 0
    for ch in year_str:
        if ch in _CN_DIGITS:
            result = result * 10 + _CN_DIGITS[ch]
    return result


def _cn_num_to_int(num_str: str) -> int:
    """Convert a Chinese numeral like '二十一' or '六' to an integer.

    Handles: 一~十, 十一~十九, 二十~二十九, 三十~三十一, etc.
    """
    if len(num_str) == 1:
        return _CN_DIGITS.get(num_str, 0)

    # Handle "十X" (11-19)
    if num_str.startswith("十"):
        rest = num_str[1:]
        return 10 + (_CN_DIGITS.get(rest, 0) if rest else 0)

    # Handle "X十Y" (20-31)
    if "十" in num_str:
        parts = num_str.split("十")
        tens = _CN_DIGITS.get(parts[0], 0) * 10
        ones = _CN_DIGITS.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0
        return tens + ones

    return 0


def _extract_raw_arabic_date(text: str) -> str:
    """Extract the raw text of the first Arabic date match."""
    m = _ARABIC_DATE_RE.search(text)
    return m.group(0) if m else ""
