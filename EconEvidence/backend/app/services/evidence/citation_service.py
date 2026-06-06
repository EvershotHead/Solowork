"""CitationService – format citation strings from evidence spans and documents."""

from __future__ import annotations

from app.models.evidence import EvidenceSpan


class CitationService:
    """Static utility for formatting citation strings."""

    @staticmethod
    def format_citation(
        document_title: str,
        page_number: int | None = None,
        section_title: str | None = None,
        quoted_text: str | None = None,
        source_url: str | None = None,
    ) -> str:
        """Format a citation string.

        Examples::

            《样例产业政策》，第 2 页，"支持先进制造业数字化转型……"
            《年报》，管理层讨论章节，"公司海外业务增长显著"
        """
        parts: list[str] = [f"《{document_title}》"]

        if page_number is not None:
            parts.append(f"第 {page_number} 页")

        if section_title is not None:
            parts.append(f"{section_title}章节")

        if quoted_text is not None:
            # Truncate long quotes
            display_text = quoted_text
            if len(display_text) > 50:
                display_text = display_text[:50] + "……"
            parts.append(f"「{display_text}」")

        citation = "，".join(parts)

        if source_url is not None:
            citation += f"（来源：{source_url}）"

        return citation

    @staticmethod
    def format_evidence_citation(
        evidence: EvidenceSpan,
        document_title: str,
        section_title: str | None = None,
    ) -> str:
        """Format citation from an EvidenceSpan object."""
        return CitationService.format_citation(
            document_title=document_title,
            page_number=evidence.page_number,
            section_title=section_title,
            quoted_text=evidence.quoted_text,
        )
