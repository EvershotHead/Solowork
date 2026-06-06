"""CursorService – manage sync cursors for incremental policy discovery."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.repositories.policy_sync_repository import PolicySyncRepository

logger = logging.getLogger(__name__)


class CursorService:
    """Manage pagination cursors for incremental policy source sync.

    Each source has at most one cursor row.  The cursor stores the adapter's
    opaque pagination state (``cursor_json``) plus a timestamp of the last
    *successful* sync.  Failed syncs must **not** overwrite the last known
    good cursor so that a subsequent run can resume from the same position.
    """

    def __init__(self, sync_repo: PolicySyncRepository) -> None:
        self.sync_repo = sync_repo

    def get_cursor(self, source_id: str) -> dict | None:
        """Return the current cursor payload for *source_id*, or ``None``."""
        row = self.sync_repo.get_cursor(source_id)
        if row is None:
            return None
        return row.cursor_json

    def save_cursor(
        self,
        source_id: str,
        adapter_name: str,
        cursor: dict,
        sync_successful: bool,
    ) -> None:
        """Persist cursor data for *source_id*.

        If *sync_successful* is ``True`` the ``last_successful_sync_at``
        timestamp is updated.  When ``False`` the cursor payload is still
        saved (so that partial progress is not lost on the next attempt)
        but the success timestamp is left unchanged.
        """
        now = datetime.now(timezone.utc)
        kwargs: dict = {
            "adapter_name": adapter_name,
            "cursor_json": cursor,
        }
        if sync_successful:
            kwargs["last_successful_sync_at"] = now

        self.sync_repo.save_cursor(source_id, **kwargs)
        logger.info(
            "保存游标 source_id=%s successful=%s keys=%s",
            source_id,
            sync_successful,
            list(cursor.keys()) if cursor else [],
        )

    def reset_cursor(self, source_id: str) -> None:
        """Reset the cursor for *source_id* so the next sync starts from scratch."""
        row = self.sync_repo.get_cursor(source_id)
        if row is not None:
            self.sync_repo.save_cursor(
                source_id,
                cursor_json=None,
                last_successful_sync_at=None,
                last_discovered_publish_date=None,
                last_external_id=None,
            )
            logger.info("已重置游标 source_id=%s", source_id)
        else:
            logger.info("游标不存在，无需重置 source_id=%s", source_id)
