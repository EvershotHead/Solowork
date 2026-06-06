"""VersionService – manage document versioning lifecycle."""

from __future__ import annotations

from sqlalchemy import select

from app.core.ids import VERSION_PREFIX, generate_id
from app.models.document import Document
from app.models.ingestion import DocumentVersion
from app.repositories.document_repository import DocumentRepository


class VersionService:
    """Create and manage document versions."""

    def __init__(self, document_repo: DocumentRepository) -> None:
        self.document_repo = document_repo

    def should_create_new_version(
        self, document: Document, content_hash: str
    ) -> bool:
        """Return ``True`` if the content has changed compared to the current version.

        If the document has no current version, a new version is always needed.
        """
        current = self.get_current_version(document.document_id)
        if current is None:
            return True
        return current.content_hash != content_hash

    def create_new_version(
        self,
        document_id: str,
        **kwargs: object,
    ) -> DocumentVersion:
        """Create a new version and mark it as current.

        Any existing current version is demoted (``is_current = False``).

        Keyword arguments are forwarded to the :class:`DocumentVersion`
        constructor (e.g. ``content_hash``, ``file_hash``, ``mime_type``, …).
        """
        # Demote existing current version(s).
        self._demote_current_versions(document_id)

        # Determine the next version number.
        version_number = self._next_version_number(document_id)

        version = self.document_repo.create_version(
            version_id=generate_id(VERSION_PREFIX),
            document_id=document_id,
            version_number=version_number,
            is_current=True,
            **kwargs,
        )

        # Update the parent document's current_version_id pointer.
        self.document_repo.update_current_version(document_id, version.version_id)

        return version

    def get_current_version(self, document_id: str) -> DocumentVersion | None:
        """Return the current version of a document, or ``None``."""
        stmt = (
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document_id,
                DocumentVersion.is_current.is_(True),
            )
            .order_by(DocumentVersion.version_number.desc())
            .limit(1)
        )
        return self.document_repo.session.execute(stmt).scalar_one_or_none()

    # ── Private helpers ────────────────────────────────────────────────────

    def _demote_current_versions(self, document_id: str) -> None:
        """Set ``is_current = False`` on all current versions of *document_id*."""
        stmt = (
            select(DocumentVersion)
            .where(
                DocumentVersion.document_id == document_id,
                DocumentVersion.is_current.is_(True),
            )
        )
        for version in self.document_repo.session.execute(stmt).scalars().all():
            version.is_current = False
        self.document_repo.session.flush()

    def _next_version_number(self, document_id: str) -> int:
        """Return the next version number for a document (max + 1)."""
        versions = self.document_repo.get_versions(document_id)
        if not versions:
            return 1
        return max(v.version_number for v in versions) + 1
