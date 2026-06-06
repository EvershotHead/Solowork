"""Deduplicator service – detect duplicate documents by hash, URL, or title similarity."""

from __future__ import annotations

from difflib import SequenceMatcher

from sqlalchemy import select

from app.models.document import Document
from app.models.ingestion import DocumentVersion
from app.repositories.document_repository import DocumentRepository


class Deduplicator:
    """Detect duplicate and near-duplicate documents."""

    def __init__(self, document_repo: DocumentRepository) -> None:
        self.document_repo = document_repo

    # ── Exact duplicate checks ─────────────────────────────────────────────

    def check_file_duplicate(self, file_hash: str) -> DocumentVersion | None:
        """Check if a file with the same hash already exists.

        Returns the existing :class:`DocumentVersion` if found, otherwise ``None``.
        """
        return self.document_repo.get_by_file_hash(file_hash)

    def check_content_duplicate(self, content_hash: str) -> Document | None:
        """Check if a document with the same content hash already exists.

        Returns the existing :class:`Document` if found, otherwise ``None``.
        """
        return self.document_repo.get_by_content_hash(content_hash)

    # ── Fuzzy / possible duplicate checks ──────────────────────────────────

    def check_possible_duplicate(
        self,
        title: str,
        canonical_url: str | None = None,
        document_number: str | None = None,
    ) -> list[str]:
        """Find possible duplicates by title similarity or matching URL/document_number.

        Returns a list of ``document_id`` values that may be duplicates.
        """
        candidate_ids: set[str] = set()

        # 1. Exact match on canonical_url
        if canonical_url:
            url_matches = self._find_by_url(canonical_url)
            candidate_ids.update(url_matches)

        # 2. Exact match on document_number
        if document_number:
            num_matches = self._find_by_document_number(document_number)
            candidate_ids.update(num_matches)

        # 3. Title similarity (fuzzy)
        title_matches = self._find_by_title_similarity(title)
        candidate_ids.update(title_matches)

        return list(candidate_ids)

    # ── Private helpers ────────────────────────────────────────────────────

    def _find_by_url(self, canonical_url: str) -> list[str]:
        """Find documents with the same canonical_url."""
        stmt = (
            select(Document.document_id)
            .where(
                Document.canonical_url == canonical_url,
                Document.is_deleted.is_(False),
            )
        )
        rows = self.document_repo.session.execute(stmt).scalars().all()
        return list(rows)

    def _find_by_document_number(self, document_number: str) -> list[str]:
        """Find documents with the same document_number."""
        stmt = (
            select(Document.document_id)
            .where(
                Document.document_number == document_number,
                Document.is_deleted.is_(False),
            )
        )
        rows = self.document_repo.session.execute(stmt).scalars().all()
        return list(rows)

    def _find_by_title_similarity(
        self,
        title: str,
        threshold: float = 0.85,
        limit: int = 50,
    ) -> list[str]:
        """Find documents with similar titles using SequenceMatcher.

        We fetch recent non-deleted documents and compare titles in-memory
        because SQL does not natively support fuzzy string matching.
        """
        stmt = (
            select(Document.document_id, Document.canonical_title)
            .where(Document.is_deleted.is_(False))
            .order_by(Document.created_at.desc())
            .limit(limit)
        )
        rows = self.document_repo.session.execute(stmt).all()

        matches: list[str] = []
        normalized_title = self._normalize_title(title)
        for doc_id, doc_title in rows:
            if doc_title is None:
                continue
            normalized_doc_title = self._normalize_title(doc_title)
            ratio = SequenceMatcher(
                None, normalized_title, normalized_doc_title
            ).ratio()
            if ratio >= threshold:
                matches.append(doc_id)

        return matches

    @staticmethod
    def _normalize_title(title: str) -> str:
        """Normalize a title for comparison: lowercase, collapse whitespace."""
        return " ".join(title.lower().split())
