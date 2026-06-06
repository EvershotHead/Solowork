"""IndexService – manage search index for documents."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.entity import Entity
from app.models.evidence import DocumentChunk

logger = logging.getLogger(__name__)


class IndexService:
    """Service for indexing documents and providing search suggestions."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # ── Indexing ────────────────────────────────────────────────────────────

    def index_document(self, document_id: str, version_id: str) -> None:
        """Index a document's chunks for search.

        - Load all chunks for the document version
        - Update search_vector if using PostgreSQL tsvector
        - For TF-IDF: mark that re-indexing is needed
        """
        # Load chunks for the given version
        stmt = select(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.version_id == version_id,
        )
        chunks = list(self.session.execute(stmt).scalars().all())

        if not chunks:
            logger.warning(
                "No chunks found for document %s version %s", document_id, version_id
            )
            return

        # Update search_vector field on each chunk with a simple text representation
        # In production, this would use PostgreSQL to_tsvector() or similar
        for chunk in chunks:
            if chunk.text_content:
                # Simple search vector: store the text content for ILIKE search
                # A real implementation would use to_tsvector for full-text search
                chunk.search_vector = chunk.text_content[:5000]

        self.session.flush()
        logger.info(
            "Indexed %d chunks for document %s version %s",
            len(chunks),
            document_id,
            version_id,
        )

    def remove_document(self, document_id: str) -> None:
        """Remove document from search index."""
        # Clear search_vector on all chunks for this document
        stmt = select(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
        )
        chunks = list(self.session.execute(stmt).scalars().all())

        for chunk in chunks:
            chunk.search_vector = None

        self.session.flush()
        logger.info("Removed document %s from search index", document_id)

    # ── Suggestions ─────────────────────────────────────────────────────────

    def get_suggestions(self, query: str, limit: int = 10) -> list[str]:
        """Get search suggestions based on document titles and entity names."""
        suggestions: list[str] = []
        pattern = f"%{query}%"

        # Suggest from document titles
        doc_stmt = (
            select(Document.canonical_title)
            .where(
                Document.is_deleted.is_(False),
                Document.canonical_title.ilike(pattern),
            )
            .limit(limit)
        )
        doc_titles = list(self.session.execute(doc_stmt).scalars().all())
        suggestions.extend(doc_titles)

        # Suggest from entity names if we still have room
        remaining = limit - len(suggestions)
        if remaining > 0:
            entity_stmt = (
                select(Entity.canonical_name)
                .where(Entity.canonical_name.ilike(pattern))
                .limit(remaining)
            )
            entity_names = list(self.session.execute(entity_stmt).scalars().all())
            suggestions.extend(entity_names)

        return suggestions[:limit]
