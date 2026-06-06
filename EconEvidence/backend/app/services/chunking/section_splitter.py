"""SectionSplitter – convert ParsedDocument sections into SectionData list."""

from __future__ import annotations

import re

from pydantic import BaseModel

from app.services.parsers.base import ParsedDocument, ParsedSection


class SectionData(BaseModel):
    """Data for creating a DocumentSection record."""

    title: str | None = None
    section_type: str = "unknown"
    level: int = 0
    order_index: int = 0
    text_content: str = ""
    page_start: int | None = None
    page_end: int | None = None
    parent_index: int | None = None  # index in the list for parent
    metadata: dict = {}


# ── Keyword mappings for section-type heuristics ──────────────────────────

_SECTION_KEYWORDS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"abstract|摘要", re.IGNORECASE), "abstract"),
    (re.compile(r"introduction|引言|前言", re.IGNORECASE), "introduction"),
    (re.compile(r"risk|风险", re.IGNORECASE), "risk_factors"),
    (re.compile(r"financial|财务|资产负债", re.IGNORECASE), "financial_statement"),
    (re.compile(r"management|管理层讨论", re.IGNORECASE), "management_discussion"),
    (re.compile(r"conclusion|结论", re.IGNORECASE), "conclusion"),
    (re.compile(r"reference|参考文献", re.IGNORECASE), "references"),
    (re.compile(r"appendix|附则|附件", re.IGNORECASE), "appendix"),
]


class SectionSplitter:
    """Convert ParsedDocument into structured sections."""

    def split(self, parsed_document: ParsedDocument) -> list[SectionData]:
        """Convert ParsedDocument.sections into SectionData list.

        - Assign order_index sequentially
        - Determine parent_index based on heading levels
        - Map section_type from ParsedSection.section_type
        - Include text_content from each section
        """
        raw_sections = parsed_document.sections
        if not raw_sections:
            # If no sections, create a single section from the full text.
            if parsed_document.text:
                return [
                    SectionData(
                        title=parsed_document.title,
                        section_type="title" if parsed_document.title else "unknown",
                        level=0,
                        order_index=0,
                        text_content=parsed_document.text,
                        metadata={},
                    )
                ]
            return []

        results: list[SectionData] = []
        # Track the most recent section index at each level to build parent links.
        # level_stack[level] = index in results list
        level_stack: dict[int, int] = {}

        for idx, sec in enumerate(raw_sections):
            # Determine section type: use heuristic, fall back to parsed value.
            section_type = self._determine_section_type(
                sec.title, sec.level, sec.text_content
            )
            if section_type == "unknown" and sec.section_type != "unknown":
                section_type = sec.section_type

            # Determine parent_index: find the closest ancestor with a lower level.
            parent_index: int | None = None
            for ancestor_level in range(sec.level - 1, -1, -1):
                if ancestor_level in level_stack:
                    parent_index = level_stack[ancestor_level]
                    break

            section_data = SectionData(
                title=sec.title,
                section_type=section_type,
                level=sec.level,
                order_index=idx,
                text_content=sec.text_content,
                page_start=sec.page_start,
                page_end=sec.page_end,
                parent_index=parent_index,
                metadata=sec.metadata,
            )
            results.append(section_data)
            level_stack[sec.level] = idx

        return results

    def _determine_section_type(
        self, title: str | None, level: int, text: str
    ) -> str:
        """Heuristic to determine section type based on title keywords.

        - Contains 'abstract'/'摘要' -> 'abstract'
        - Contains 'introduction'/'引言'/'前言' -> 'introduction'
        - Contains 'risk'/'风险' -> 'risk_factors'
        - Contains 'financial'/'财务'/'资产负债' -> 'financial_statement'
        - Contains 'management'/'管理层讨论' -> 'management_discussion'
        - Contains 'conclusion'/'结论' -> 'conclusion'
        - Contains 'reference'/'参考文献' -> 'references'
        - Contains 'appendix'/'附则'/'附件' -> 'appendix'
        - Level 0 and first section -> 'title'
        - Default -> 'unknown'
        """
        if title:
            for pattern, section_type in _SECTION_KEYWORDS:
                if pattern.search(title):
                    return section_type

        # Level 0 with no keyword match – likely the title section.
        if level == 0:
            return "title"

        return "unknown"
