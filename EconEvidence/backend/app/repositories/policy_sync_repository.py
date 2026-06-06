"""Policy sync repository – data access for sync runs, cursors, discovered items, and attachments."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.policy_sync import (
    PolicyAttachment,
    PolicyDiscoveredItem,
    PolicySourceCursor,
    PolicySourceSyncRun,
)


class PolicySyncRepository:
    """Repository for policy source sync operations."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # ── SyncRun operations ────────────────────────────────────────────────

    def create_sync_run(self, **kwargs: Any) -> PolicySourceSyncRun:
        """Create a new PolicySourceSyncRun record."""
        instance = PolicySourceSyncRun(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update_sync_run(
        self, sync_run_id: str, **kwargs: Any
    ) -> PolicySourceSyncRun | None:
        """Update a sync run by ``sync_run_id``. Returns None if not found."""
        stmt = select(PolicySourceSyncRun).where(
            PolicySourceSyncRun.sync_run_id == sync_run_id
        )
        instance = self.session.execute(stmt).scalar_one_or_none()
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    def get_sync_run(self, sync_run_id: str) -> PolicySourceSyncRun | None:
        """Look up a sync run by ``sync_run_id``."""
        stmt = select(PolicySourceSyncRun).where(
            PolicySourceSyncRun.sync_run_id == sync_run_id
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def list_sync_runs(
        self,
        *,
        source_id: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[PolicySourceSyncRun], int]:
        """Return a filtered, paginated list of sync runs and the total count."""
        base = select(PolicySourceSyncRun)

        if source_id is not None:
            base = base.where(PolicySourceSyncRun.source_id == source_id)
        if status is not None:
            base = base.where(PolicySourceSyncRun.status == status)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        offset = (page - 1) * page_size
        data_stmt = base.order_by(PolicySourceSyncRun.created_at.desc()).offset(
            offset
        ).limit(page_size)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    # ── Cursor operations ─────────────────────────────────────────────────

    def get_cursor(self, source_id: str) -> PolicySourceCursor | None:
        """Look up a cursor by ``source_id``."""
        stmt = select(PolicySourceCursor).where(
            PolicySourceCursor.source_id == source_id
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def save_cursor(self, source_id: str, **kwargs: Any) -> PolicySourceCursor:
        """Create or update a cursor for the given ``source_id``."""
        existing = self.get_cursor(source_id)
        if existing is not None:
            for key, value in kwargs.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            self.session.flush()
            return existing
        instance = PolicySourceCursor(source_id=source_id, **kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    # ── DiscoveredItem operations ─────────────────────────────────────────

    def create_discovered_item(self, **kwargs: Any) -> PolicyDiscoveredItem:
        """Create a new PolicyDiscoveredItem record."""
        instance = PolicyDiscoveredItem(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def update_discovered_item(
        self, discovery_id: str, **kwargs: Any
    ) -> PolicyDiscoveredItem | None:
        """Update a discovered item by ``discovery_id``. Returns None if not found."""
        stmt = select(PolicyDiscoveredItem).where(
            PolicyDiscoveredItem.discovery_id == discovery_id
        )
        instance = self.session.execute(stmt).scalar_one_or_none()
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance

    def list_discovered_items(
        self,
        sync_run_id: str,
        *,
        status: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[PolicyDiscoveredItem], int]:
        """Return a filtered, paginated list of discovered items for a sync run."""
        base = select(PolicyDiscoveredItem).where(
            PolicyDiscoveredItem.sync_run_id == sync_run_id
        )

        if status is not None:
            base = base.where(PolicyDiscoveredItem.status == status)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = self.session.execute(count_stmt).scalar_one()

        offset = (page - 1) * page_size
        data_stmt = base.order_by(PolicyDiscoveredItem.created_at.desc()).offset(
            offset
        ).limit(page_size)
        items = list(self.session.execute(data_stmt).scalars().all())

        return items, total

    def check_external_id_exists(self, source_id: str, source_external_id: str) -> bool:
        """Check if a policy with the given source_id + source_external_id already exists."""
        from app.models.policy import PolicyProfile

        stmt = select(func.count()).select_from(PolicyProfile).where(
            PolicyProfile.source_id == source_id,
            PolicyProfile.source_external_id == source_external_id,
        )
        count = self.session.execute(stmt).scalar_one()
        return count > 0

    # ── Attachment operations ─────────────────────────────────────────────

    def create_attachment(self, **kwargs: Any) -> PolicyAttachment:
        """Create a new PolicyAttachment record."""
        instance = PolicyAttachment(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_attachments_for_document(
        self, document_id: str
    ) -> list[PolicyAttachment]:
        """Return all attachments for a document."""
        stmt = select(PolicyAttachment).where(
            PolicyAttachment.document_id == document_id
        )
        return list(self.session.execute(stmt).scalars().all())

    def update_attachment(
        self, attachment_id: str, **kwargs: Any
    ) -> PolicyAttachment | None:
        """Update an attachment by ``attachment_id``. Returns None if not found."""
        stmt = select(PolicyAttachment).where(
            PolicyAttachment.attachment_id == attachment_id
        )
        instance = self.session.execute(stmt).scalar_one_or_none()
        if instance is None:
            return None
        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        self.session.flush()
        return instance
