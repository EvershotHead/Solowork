"""SemanticSearchService – search using semantic similarity with TF-IDF fallback."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.document import Document
from app.models.evidence import DocumentChunk, DocumentSection

logger = logging.getLogger(__name__)


# ── Embedding provider interface ────────────────────────────────────────────


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of document texts."""

    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """Embed a single query text."""


class TfidfEmbeddingProvider(EmbeddingProvider):
    """TF-IDF based embedding provider – no external API needed."""

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2))
        self.fitted = False
        self.document_vectors: np.ndarray | None = None
        self.document_texts: list[str] = []

    def fit(self, texts: list[str]) -> None:
        """Fit TF-IDF on document corpus."""
        if not texts:
            return
        self.document_texts = texts
        self.document_vectors = self.vectorizer.fit_transform(texts).toarray()
        self.fitted = True

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Transform documents to TF-IDF vectors."""
        if not texts:
            return []
        if not self.fitted:
            self.fit(texts)
        vectors = self.vectorizer.transform(texts).toarray()
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        """Transform query to TF-IDF vector."""
        if not self.fitted:
            # Fit on the query itself as a minimal fallback
            self.fit([text])
        vector = self.vectorizer.transform([text]).toarray()
        return vector[0].tolist()


# ── Semantic search service ────────────────────────────────────────────────


class SemanticSearchService:
    """Search using semantic similarity with TF-IDF fallback."""

    def __init__(
        self,
        session: Session,
        provider: EmbeddingProvider | None = None,
    ) -> None:
        self.session = session
        self.provider = provider or TfidfEmbeddingProvider()
        self._cache_key: str | None = None
        self._cached_chunks: list[DocumentChunk] = []
        self._cached_documents: dict[str, Document] = {}
        self._cached_sections: dict[str, DocumentSection | None] = {}

    def search(
        self,
        query: str,
        document_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        date_from: Any = None,
        date_to: Any = None,
        top_k: int = 20,
    ) -> list[dict[str, Any]]:
        """Search using semantic similarity.

        1. Load all chunk texts from database (with filters)
        2. Compute embeddings if not cached
        3. Compute cosine similarity with query
        4. Return top_k results with scores
        """
        # Load chunks with associated documents
        chunks, documents_map, sections_map = self._load_chunks(
            document_types=document_types,
            source_ids=source_ids,
            date_from=date_from,
            date_to=date_to,
        )

        if not chunks:
            return []

        # Build corpus texts
        texts = [chunk.text_content or "" for chunk in chunks]

        # Fit provider on corpus if needed
        if isinstance(self.provider, TfidfEmbeddingProvider) and not self.provider.fitted:
            self.provider.fit(texts)

        # Compute embeddings
        doc_embeddings = self.provider.embed_documents(texts)
        query_embedding = self.provider.embed_query(query)

        if not doc_embeddings or not query_embedding:
            return []

        # Compute cosine similarity
        doc_matrix = np.array(doc_embeddings)
        query_vector = np.array(query_embedding).reshape(1, -1)

        # Handle dimension mismatch
        if doc_matrix.shape[1] != query_vector.shape[1]:
            logger.warning(
                "Embedding dimension mismatch: docs=%d, query=%d. Falling back to keyword scoring.",
                doc_matrix.shape[1],
                query_vector.shape[1],
            )
            return []

        similarities = cosine_similarity(query_vector, doc_matrix)[0]

        # Build results sorted by similarity
        scored: list[tuple[float, DocumentChunk]] = list(zip(similarities, chunks))
        scored.sort(key=lambda x: x[0], reverse=True)

        results: list[dict[str, Any]] = []
        for score, chunk in scored[:top_k]:
            if score <= 0:
                continue

            document = documents_map.get(chunk.document_id)
            if document is None:
                continue

            section = sections_map.get(chunk.section_id or "")
            results.append(self._build_result(chunk, float(score), document, section))

        return results

    # ── Internal helpers ────────────────────────────────────────────────────

    def _load_chunks(
        self,
        document_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        date_from: Any = None,
        date_to: Any = None,
    ) -> tuple[
        list[DocumentChunk],
        dict[str, Document],
        dict[str, DocumentSection | None],
    ]:
        """Load chunks from database with document-level filters."""
        # First, find matching document IDs
        doc_stmt = select(Document).where(Document.is_deleted.is_(False))

        if document_types:
            doc_stmt = doc_stmt.where(Document.document_type.in_(document_types))
        if source_ids:
            doc_stmt = doc_stmt.where(Document.source_id.in_(source_ids))
        if date_from is not None:
            doc_stmt = doc_stmt.where(Document.publish_date >= date_from)
        if date_to is not None:
            doc_stmt = doc_stmt.where(Document.publish_date <= date_to)

        documents = list(self.session.execute(doc_stmt).scalars().all())
        documents_map: dict[str, Document] = {d.document_id: d for d in documents}
        doc_ids = list(documents_map.keys())

        if not doc_ids:
            return [], {}, {}

        # Load chunks for these documents
        chunk_stmt = select(DocumentChunk).where(
            DocumentChunk.document_id.in_(doc_ids),
        )
        chunks = list(self.session.execute(chunk_stmt).scalars().all())

        # Load sections referenced by chunks
        section_ids = {c.section_id for c in chunks if c.section_id}
        sections_map: dict[str, DocumentSection | None] = {}
        if section_ids:
            sec_stmt = select(DocumentSection).where(
                DocumentSection.section_id.in_(section_ids),
            )
            for sec in self.session.execute(sec_stmt).scalars().all():
                sections_map[sec.section_id] = sec

        # Fill None for missing sections
        for sid in section_ids:
            if sid not in sections_map:
                sections_map[sid] = None

        return chunks, documents_map, sections_map

    @staticmethod
    def _build_result(
        chunk: DocumentChunk,
        score: float,
        document: Document,
        section: DocumentSection | None = None,
    ) -> dict[str, Any]:
        """Build search result dict from chunk."""
        snippet = chunk.text_content or ""
        if len(snippet) > 200:
            snippet = snippet[:200] + "……"

        return {
            "document_id": document.document_id,
            "version_id": chunk.version_id,
            "chunk_id": chunk.chunk_id,
            "title": document.canonical_title,
            "document_type": document.document_type,
            "source_name": None,
            "publish_date": document.publish_date,
            "score": score,
            "snippet": snippet,
            "page_number": chunk.page_start,
            "section_title": section.title if section else None,
            "source_url": document.source_url,
            "evidence_id": None,
        }
