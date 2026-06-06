"""PolicyDiffService – compare two policy texts and produce structured diffs."""

from __future__ import annotations

import difflib
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ── Section splitting patterns ────────────────────────────────────────────

_SECTION_HEADER_PATTERN = re.compile(
    r"^(第[一二三四五六七八九十百千]+[章节条编部分]|[一二三四五六七八九十]+[、.．]|"
    r"[\(（][一二三四五六七八九十]+[\)）]|"
    r"第\d+[章节条编部分]|\d+[、.．]\s*)\s*(.+)",
    re.MULTILINE,
)


class PolicyDiffService:
    """Compare two policy texts and produce structured diffs.

    Provides metadata diff, section-level diff, and sentence-level diff
    with a human-readable summary.
    """

    def compare_policies(
        self,
        left_text: str,
        right_text: str,
        left_metadata: dict | None = None,
        right_metadata: dict | None = None,
    ) -> dict:
        """Compare two policy texts.

        Returns:
        {
            "metadata_changes": [
                {"field": "effective_date", "left": "2026-07-01", "right": "2026-08-01"}
            ],
            "added_sections": ["新增加强监管章节"],
            "removed_sections": ["删除旧版第三条"],
            "modified_sections": [
                {
                    "section_title": "财政支持",
                    "change_type": "modified",
                    "left_content": "...",
                    "right_content": "..."
                }
            ],
            "added_sentences": ["新增：支持数字化转型"],
            "removed_sentences": ["删除：原补贴标准"],
            "summary": [
                "新增 2 个章节",
                "删除 1 个章节",
                "生效日期由 2026-07-01 调整为 2026-08-01"
            ]
        }
        """
        left_metadata = left_metadata or {}
        right_metadata = right_metadata or {}

        # Metadata diff
        metadata_changes = self._diff_metadata(left_metadata, right_metadata)

        # Section-level diff
        left_sections = self._split_sections(left_text)
        right_sections = self._split_sections(right_text)

        added_sections: list[str] = []
        removed_sections: list[str] = []
        modified_sections: list[dict] = []

        left_section_map = {title: content for title, content in left_sections}
        right_section_map = {title: content for title, content in right_sections}

        left_titles = list(left_section_map.keys())
        right_titles = list(right_section_map.keys())

        # Find added sections (in right but not in left)
        for title in right_titles:
            if title not in left_section_map:
                added_sections.append(title)
            elif left_section_map[title] != right_section_map[title]:
                modified_sections.append({
                    "section_title": title,
                    "change_type": "modified",
                    "left_content": left_section_map[title],
                    "right_content": right_section_map[title],
                })

        # Find removed sections (in left but not in right)
        for title in left_titles:
            if title not in right_section_map:
                removed_sections.append(title)

        # Sentence-level diff
        added_sentences, removed_sentences, _ = self._diff_texts(left_text, right_text)

        # Build summary
        summary = self._build_summary(
            metadata_changes=metadata_changes,
            added_sections=added_sections,
            removed_sections=removed_sections,
            modified_sections=modified_sections,
            added_sentences=added_sentences,
            removed_sentences=removed_sentences,
        )

        return {
            "metadata_changes": metadata_changes,
            "added_sections": added_sections,
            "removed_sections": removed_sections,
            "modified_sections": modified_sections,
            "added_sentences": added_sentences[:50],  # Cap for readability
            "removed_sentences": removed_sentences[:50],
            "summary": summary,
        }

    def _diff_texts(
        self, left: str, right: str
    ) -> tuple[list[str], list[str], list[str]]:
        """Diff two texts at the sentence level.

        Returns (added_sentences, removed_sentences, unchanged_sentences).
        """
        left_sentences = self._split_sentences(left)
        right_sentences = self._split_sentences(right)

        matcher = difflib.SequenceMatcher(
            None, left_sentences, right_sentences, autojunk=False
        )

        added: list[str] = []
        removed: list[str] = []
        unchanged: list[str] = []

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                unchanged.extend(left_sentences[i1:i2])
            elif tag == "insert":
                added.extend(right_sentences[j1:j2])
            elif tag == "delete":
                removed.extend(left_sentences[i1:i2])
            elif tag == "replace":
                removed.extend(left_sentences[i1:i2])
                added.extend(right_sentences[j1:j2])

        return added, removed, unchanged

    def _diff_metadata(
        self, left: dict, right: dict
    ) -> list[dict]:
        """Compare two metadata dicts and return a list of field changes.

        Only compares scalar values (str, int, float, bool, None).
        """
        changes: list[dict] = []
        all_keys = set(left.keys()) | set(right.keys())

        for key in sorted(all_keys):
            left_val = left.get(key)
            right_val = right.get(key)

            # Skip non-scalar values and None-to-None
            if isinstance(left_val, (list, dict)) or isinstance(right_val, (list, dict)):
                continue
            if left_val == right_val:
                continue

            changes.append({
                "field": key,
                "left": left_val,
                "right": right_val,
            })

        return changes

    # ── Helpers ────────────────────────────────────────────────────────────

    def _split_sections(self, text: str) -> list[tuple[str, str]]:
        """Split policy text into (section_title, section_content) pairs."""
        sections: list[tuple[str, str]] = []
        matches = list(_SECTION_HEADER_PATTERN.finditer(text))

        if not matches:
            # No section headers found; treat entire text as one section
            if text.strip():
                sections.append(("全文", text.strip()))
            return sections

        # Content before first section header
        preamble = text[:matches[0].start()].strip()
        if preamble:
            sections.append(("前言", preamble))

        for idx, match in enumerate(matches):
            title = match.group(0).strip()
            start = match.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            content = text[start:end].strip()
            sections.append((title, content))

        return sections

    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences for fine-grained diff."""
        parts = re.split(r"[。！？；\n]", text)
        return [p.strip() for p in parts if p.strip() and len(p.strip()) > 4]

    def _build_summary(
        self,
        *,
        metadata_changes: list[dict],
        added_sections: list[str],
        removed_sections: list[str],
        modified_sections: list[dict],
        added_sentences: list[str],
        removed_sentences: list[str],
    ) -> list[str]:
        """Build a human-readable summary of the comparison."""
        summary: list[str] = []

        if added_sections:
            summary.append(f"新增 {len(added_sections)} 个章节")
        if removed_sections:
            summary.append(f"删除 {len(removed_sections)} 个章节")
        if modified_sections:
            summary.append(f"修改 {len(modified_sections)} 个章节")

        for change in metadata_changes:
            field = change["field"]
            left_val = change["left"]
            right_val = change["right"]
            if left_val is None:
                summary.append(f"{field} 新增为 {right_val}")
            elif right_val is None:
                summary.append(f"{field} 已删除（原值: {left_val}）")
            else:
                summary.append(f"{field}由 {left_val} 调整为 {right_val}")

        if added_sentences:
            summary.append(f"新增 {len(added_sentences)} 个语句")
        if removed_sentences:
            summary.append(f"删除 {len(removed_sentences)} 个语句")

        if not summary:
            summary.append("两份政策文本无差异")

        return summary
