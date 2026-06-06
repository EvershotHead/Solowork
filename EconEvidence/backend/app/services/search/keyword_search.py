"""KeywordSearchService – search using keyword matching (ILIKE)."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import DocumentChunk, DocumentSection

logger = logging.getLogger(__name__)


class KeywordSearchService:
    """Search across documents, sections, chunks, and entities using ILIKE."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def search(
        self,
        query: str,
        document_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        date_from: Any = None,
        date_to: Any = None,
        top_k: int = 20,
    ) -> list[dict[str, Any]]:
        """Search using keyword matching (ILIKE).

        Search across:
        - Document.canonical_title
        - Document.issuer
        - Document.document_number
        - DocumentSection.title
        - DocumentChunk.text_content
        - Entity.canonical_name

        Returns list of dicts with search result fields.
        """
        results: list[dict[str, Any]] = []
        pattern = f"%{query}%"

        # ── Search documents ────────────────────────────────────────────────
        doc_stmt = select(Document).where(
            Document.is_deleted.is_(False),
            or_(
                Document.canonical_title.ilike(pattern),
                Document.issuer.ilike(pattern),
                Document.document_number.ilike(pattern),
            ),
        )

        if document_types:
            doc_stmt = doc_stmt.where(Document.document_type.in_(document_types))
        if source_ids:
            doc_stmt = doc_stmt.where(Document.source_id.in_(source_ids))
        if date_from is not None:
            doc_stmt = doc_stmt.where(Document.publish_date >= date_from)
        if date_to is not None:
            doc_stmt = doc_stmt.where(Document.publish_date <= date_to)

        documents = list(self.session.execute(doc_stmt).scalars().all())

        for doc in documents:
            # Score based on title match
            score = self._score_result(query, doc.canonical_title or "")
            if doc.issuer and query.lower() in (doc.issuer or "").lower():
                score = max(score, self._score_result(query, doc.issuer))
            if doc.document_number and query.lower() in (doc.document_number or "").lower():
                score = max(score, self._score_result(query, doc.document_number))

            results.append(
                {
                    "document_id": doc.document_id,
                    "version_id": doc.current_version_id,
                    "chunk_id": None,
                    "title": doc.canonical_title,
                    "document_type": doc.document_type,
                    "source_name": None,
                    "publish_date": doc.publish_date,
                    "score": score,
                    "snippet": doc.canonical_title or "",
                    "page_number": None,
                    "section_title": None,
                    "source_url": doc.source_url,
                    "evidence_id": None,
                }
            )

        # ── Search sections ─────────────────────────────────────────────────
        sec_stmt = select(DocumentSection).where(
            DocumentSection.title.ilike(pattern),
        )
        sections = list(self.session.execute(sec_stmt).scalars().all())

        for sec in sections:
            # Fetch the associated document for context
            doc_stmt2 = select(Document).where(
                Document.document_id == sec.document_id,
                Document.is_deleted.is_(False),
            )
            sec_doc = self.session.execute(doc_stmt2).scalar_one_or_none()
            if sec_doc is None:
                continue

            # Apply document-level filters
            if document_types and sec_doc.document_type not in document_types:
                continue
            if source_ids and sec_doc.source_id not in source_ids:
                continue
            if date_from is not None and sec_doc.publish_date and sec_doc.publish_date < date_from:
                continue
            if date_to is not None and sec_doc.publish_date and sec_doc.publish_date > date_to:
                continue

            score = self._score_result(query, sec.title or "")
            results.append(
                {
                    "document_id": sec_doc.document_id,
                    "version_id": sec.version_id,
                    "chunk_id": None,
                    "title": sec_doc.canonical_title,
                    "document_type": sec_doc.document_type,
                    "source_name": None,
                    "publish_date": sec_doc.publish_date,
                    "score": score,
                    "snippet": sec.title or "",
                    "page_number": sec.page_start,
                    "section_title": sec.title,
                    "source_url": sec_doc.source_url,
                    "evidence_id": None,
                }
            )

        # ── Search chunks ───────────────────────────────────────────────────
        chunk_stmt = select(DocumentChunk).where(
            DocumentChunk.text_content.ilike(pattern),
        )
        chunks = list(self.session.execute(chunk_stmt).scalars().all())

        for chunk in chunks:
            # Fetch the associated document for context
            doc_stmt3 = select(Document).where(
                Document.document_id == chunk.document_id,
                Document.is_deleted.is_(False),
            )
            chunk_doc = self.session.execute(doc_stmt3).scalar_one_or_none()
            if chunk_doc is None:
                continue

            # Apply document-level filters
            if document_types and chunk_doc.document_type not in document_types:
                continue
            if source_ids and chunk_doc.source_id not in source_ids:
                continue
            if date_from is not None and chunk_doc.publish_date and chunk_doc.publish_date < date_from:
                continue
            if date_to is not None and chunk_doc.publish_date and chunk_doc.publish_date > date_to:
                continue

            score = self._score_result(query, chunk.text_content or "")

            # Build snippet: find the matching region
            snippet = self._extract_snippet(query, chunk.text_content)

            # Fetch section title if available
            section_title: str | None = None
            if chunk.section_id:
                sec_stmt2 = select(DocumentSection).where(
                    DocumentSection.section_id == chunk.section_id
                )
                chunk_sec = self.session.execute(sec_stmt2).scalar_one_or_none()
                if chunk_sec is not None:
                    section_title = chunk_sec.title

            results.append(
                {
                    "document_id": chunk_doc.document_id,
                    "version_id": chunk.version_id,
                    "chunk_id": chunk.chunk_id,
                    "title": chunk_doc.canonical_title,
                    "document_type": chunk_doc.document_type,
                    "source_name": None,
                    "publish_date": chunk_doc.publish_date,
                    "score": score,
                    "snippet": snippet,
                    "page_number": chunk.page_start,
                    "section_title": section_title,
                    "source_url": chunk_doc.source_url,
                    "evidence_id": None,
                }
            )

        # ── Search entities ─────────────────────────────────────────────────
        entity_stmt = select(Entity).where(
            Entity.canonical_name.ilike(pattern),
        )
        entities = list(self.session.execute(entity_stmt).scalars().all())

        for entity in entities:
            score = self._score_result(query, entity.canonical_name)
            results.append(
                {
                    "document_id": None,
                    "version_id": None,
                    "chunk_id": None,
                    "title": entity.canonical_name,
                    "document_type": "entity",
                    "source_name": None,
                    "publish_date": None,
                    "score": score,
                    "snippet": f"实体：{entity.canonical_name}（{entity.entity_type}）",
                    "page_number": None,
                    "section_title": None,
                    "source_url": None,
                    "evidence_id": None,
                }
            )

        # ── Deduplicate by (document_id, chunk_id) and sort ─────────────────
        seen: set[tuple[str | None, str | None]] = set()
        deduped: list[dict[str, Any]] = []
        for r in sorted(results, key=lambda x: x["score"], reverse=True):
            key = (r["document_id"], r["chunk_id"])
            if key not in seen:
                seen.add(key)
                deduped.append(r)

        return deduped[:top_k]

    # ── Scoring ─────────────────────────────────────────────────────────────

    @staticmethod
    def _score_result(query: str, field_value: str) -> float:
        """Simple scoring: exact match = 1.0, starts_with = 0.8, contains = 0.7."""
        if not field_value:
            return 0.0

        query_lower = query.lower()
        field_lower = field_value.lower()

        if field_lower == query_lower:
            return 1.0
        if field_lower.startswith(query_lower):
            return 0.8
        if query_lower in field_lower:
            return 0.7
        return 0.0

    @staticmethod
    def _extract_snippet(query: str, text: str, max_length: int = 200) -> str:
        """Extract a snippet around the first match of the query in text."""
        if not text:
            return ""

        idx = text.lower().find(query.lower())
        if idx == -1:
            return text[:max_length] + ("……" if len(text) > max_length else "")

        # Center the snippet around the match
        start = max(0, idx - max_length // 4)
        end = min(len(text), start + max_length)
        snippet = text[start:end]
        if start > 0:
            snippet = "……" + snippet
        if end < len(text):
            snippet = snippet + "……"
        return snippet
