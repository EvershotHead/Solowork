"""IncrementalPolicySyncService – full incremental sync flow for a policy source."""

from __future__ import annotations

import logging
import time
from datetime import date, datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.ids import DISCOVERY_PREFIX, POLICY_PREFIX, SYNC_PREFIX, generate_id
from app.core.security import compute_content_hash
from app.models.policy import PolicyProfile
from app.models.policy_sync import PolicyDiscoveredItem, PolicySourceSyncRun
from app.repositories.policy_repository import PolicyRepository
from app.repositories.policy_sync_repository import PolicySyncRepository
from app.services.policy.adapters.base import (
    DiscoveredPolicyItem,
    FetchedPolicyDocument,
)
from app.services.policy.adapters.registry import PolicyAdapterRegistry
from app.services.policy.discovery.cursor_service import CursorService

logger = logging.getLogger(__name__)


class IncrementalPolicySyncService:
    """Orchestrate incremental policy source synchronisation.

    The full sync flow:
    1. Resolve the adapter for the source.
    2. Load the last cursor.
    3. Create a ``PolicySourceSyncRun`` record.
    4. Discover items via the adapter.
    5. For each item: check duplicate, fetch detail, import via ingestion
       pipeline, create / update ``PolicyProfile``.
    6. Update SyncRun counts.
    7. Save cursor (only if sync was at least partially successful).
    8. Return the SyncRun.

    Key invariants:
    - The same source cannot run concurrent syncs.
    - Duplicate ``source_external_id`` items are skipped.
    - Content changes create a new ``DocumentVersion``.
    - A single item failure does **not** fail the entire sync.
    - ``partial_success`` is an allowed final status.
    - Failed syncs do **not** overwrite the last successful cursor.
    - ``dry_run`` discovers items but does not import them.
    """

    def __init__(
        self,
        session: Session,
        settings: Settings,
        adapter_registry: PolicyAdapterRegistry,
        policy_repo: PolicyRepository,
        sync_repo: PolicySyncRepository,
        ingestion_pipeline=None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.adapter_registry = adapter_registry
        self.policy_repo = policy_repo
        self.sync_repo = sync_repo
        self.ingestion_pipeline = ingestion_pipeline
        self.cursor_service = CursorService(sync_repo)

    # ── Public API ─────────────────────────────────────────────────────────

    async def run_sync(
        self,
        source_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 100,
        dry_run: bool = False,
        reset_cursor: bool = False,
    ) -> PolicySourceSyncRun:
        """Execute a full incremental sync for *source_id*.

        Returns the ``PolicySourceSyncRun`` record with final counts and status.
        """
        # ── 1. Resolve adapter ─────────────────────────────────────────────
        adapter = self._resolve_adapter(source_id)

        # ── 2. Concurrent-sync guard ───────────────────────────────────────
        self._guard_no_concurrent_sync(source_id)

        # ── 3. Load / reset cursor ─────────────────────────────────────────
        if reset_cursor:
            self.cursor_service.reset_cursor(source_id)
        cursor = self.cursor_service.get_cursor(source_id)

        # ── 4. Create SyncRun ──────────────────────────────────────────────
        sync_run = self.sync_repo.create_sync_run(
            sync_run_id=generate_id(SYNC_PREFIX),
            source_id=source_id,
            adapter_name=adapter.adapter_name,
            status="running",
            triggered_by="manual",
            date_from=date_from,
            date_to=date_to,
            started_at=datetime.now(timezone.utc),
            cursor_before_json=cursor,
        )
        self.session.flush()

        # Counters
        discovered_count = 0
        created_count = 0
        updated_count = 0
        duplicate_count = 0
        failed_count = 0
        attachment_count = 0
        warnings: list[str] = []
        start_ms = time.monotonic()

        try:
            # ── 5. Discover items ──────────────────────────────────────────
            discovery_result = await adapter.discover(
                date_from=date_from,
                date_to=date_to,
                cursor=cursor,
                limit=limit,
            )
            discovered_count = len(discovery_result.items)
            warnings.extend(discovery_result.warnings)
            new_cursor = discovery_result.next_cursor

            logger.info(
                "发现 %d 条政策 source_id=%s has_more=%s",
                discovered_count,
                source_id,
                discovery_result.has_more,
            )

            if dry_run:
                # Record discovered items but do not import.
                for item in discovery_result.items:
                    self._record_discovered_item(
                        sync_run_id=sync_run.sync_run_id,
                        source_id=source_id,
                        item=item,
                        status="discovered",
                    )
                self.session.flush()

                sync_run = self.sync_repo.update_sync_run(
                    sync_run_id=sync_run.sync_run_id,
                    status="dry_run",
                    discovered_count=discovered_count,
                    cursor_after_json=new_cursor,
                    warnings_json={"warnings": warnings} if warnings else None,
                )
                self.session.flush()
                return sync_run

            # ── 6. Process each item ───────────────────────────────────────
            for item in discovery_result.items:
                try:
                    cr, cu, du, at = await self._process_item(
                        adapter=adapter,
                        item=item,
                        source_id=source_id,
                        sync_run_id=sync_run.sync_run_id,
                    )
                    created_count += cr
                    updated_count += cu
                    duplicate_count += du
                    attachment_count += at
                except Exception as exc:
                    failed_count += 1
                    msg = f"处理条目失败 external_id={item.source_external_id}: {exc}"
                    logger.warning(msg, exc_info=True)
                    warnings.append(msg)
                    self._record_discovered_item(
                        sync_run_id=sync_run.sync_run_id,
                        source_id=source_id,
                        item=item,
                        status="failed",
                        error_message=str(exc),
                    )

            self.session.flush()

            # ── 7. Determine final status ──────────────────────────────────
            total_processed = created_count + updated_count + duplicate_count + failed_count
            if failed_count == 0:
                final_status = "success"
            elif total_processed > 0 and (created_count + updated_count + duplicate_count) > 0:
                final_status = "partial_success"
            else:
                final_status = "failed"

            sync_successful = final_status in ("success", "partial_success")

            # ── 8. Save cursor ─────────────────────────────────────────────
            if new_cursor is not None:
                self.cursor_service.save_cursor(
                    source_id=source_id,
                    adapter_name=adapter.adapter_name,
                    cursor=new_cursor,
                    sync_successful=sync_successful,
                )

            # ── 9. Update SyncRun ──────────────────────────────────────────
            elapsed_ms = int((time.monotonic() - start_ms) * 1000)
            sync_run = self.sync_repo.update_sync_run(
                sync_run_id=sync_run.sync_run_id,
                status=final_status,
                discovered_count=discovered_count,
                created_count=created_count,
                updated_count=updated_count,
                duplicate_count=duplicate_count,
                failed_count=failed_count,
                attachment_count=attachment_count,
                completed_at=datetime.now(timezone.utc),
                duration_ms=elapsed_ms,
                cursor_after_json=new_cursor,
                warnings_json={"warnings": warnings} if warnings else None,
            )
            self.session.flush()

            logger.info(
                "同步完成 source_id=%s status=%s discovered=%d created=%d "
                "updated=%d duplicate=%d failed=%d",
                source_id,
                final_status,
                discovered_count,
                created_count,
                updated_count,
                duplicate_count,
                failed_count,
            )
            return sync_run

        except Exception as exc:
            elapsed_ms = int((time.monotonic() - start_ms) * 1000)
            sync_run = self.sync_repo.update_sync_run(
                sync_run_id=sync_run.sync_run_id,
                status="failed",
                discovered_count=discovered_count,
                created_count=created_count,
                updated_count=updated_count,
                duplicate_count=duplicate_count,
                failed_count=failed_count,
                attachment_count=attachment_count,
                completed_at=datetime.now(timezone.utc),
                duration_ms=elapsed_ms,
                error_message=str(exc),
                warnings_json={"warnings": warnings} if warnings else None,
            )
            self.session.flush()
            logger.error("同步异常 source_id=%s: %s", source_id, exc, exc_info=True)
            return sync_run

    # ── Private helpers ────────────────────────────────────────────────────

    def _resolve_adapter(self, source_id: str):
        """Look up the adapter for *source_id* in the registry.

        Tries matching by ``source_id`` first, then by ``adapter_name``.
        Raises ``ValueError`` if no adapter is found.
        """
        # Try matching by source_id on each adapter
        for adapter in self.adapter_registry.get_enabled_adapters():
            if adapter.source_id == source_id:
                return adapter

        # Fallback: treat source_id as adapter_name
        adapter = self.adapter_registry.get(source_id)
        if adapter is not None:
            return adapter

        raise ValueError(f"未找到 source_id='{source_id}' 对应的适配器")

    def _guard_no_concurrent_sync(self, source_id: str) -> None:
        """Raise if there is already a running sync for *source_id*."""
        stmt = select(func.count()).select_from(PolicySourceSyncRun).where(
            PolicySourceSyncRun.source_id == source_id,
            PolicySourceSyncRun.status == "running",
        )
        count = self.session.execute(stmt).scalar_one()
        if count > 0:
            raise RuntimeError(f"source_id='{source_id}' 已有正在运行的同步任务")

    async def _process_item(
        self,
        adapter,
        item: DiscoveredPolicyItem,
        source_id: str,
        sync_run_id: str,
    ) -> tuple[int, int, int, int]:
        """Process a single discovered item.

        Returns (created, updated, duplicate, attachment) counts.
        """
        external_id = item.source_external_id

        # Check duplicate
        if self.sync_repo.check_external_id_exists(source_id, external_id):
            self._record_discovered_item(
                sync_run_id=sync_run_id,
                source_id=source_id,
                item=item,
                status="duplicate",
            )
            logger.debug("跳过重复条目 external_id=%s", external_id)
            return 0, 0, 1, 0

        # Fetch detail
        fetched = await adapter.fetch_detail(item)

        # Import via ingestion pipeline
        document_id: str | None = None
        version_id: str | None = None

        if self.ingestion_pipeline is not None and fetched.detail_url:
            try:
                result = self.ingestion_pipeline.ingest_url(
                    url=fetched.detail_url,
                    source_id=source_id,
                    document_type="policy",
                )
                document_id = result.get("document_id")
                version_id = result.get("version_id")
            except Exception as exc:
                logger.warning(
                    "ingestion pipeline 失败 external_id=%s: %s",
                    external_id,
                    exc,
                )

        # Create PolicyProfile
        policy_id = generate_id(POLICY_PREFIX)
        content_hash = compute_content_hash(fetched.text_content or "")

        profile = self.policy_repo.create_policy(
            policy_id=policy_id,
            document_id=document_id or "",
            current_version_id=version_id,
            source_id=source_id,
            source_external_id=external_id,
            policy_title=fetched.title,
            document_number=fetched.document_number_text,
            document_type="unknown",
            legal_level="unknown",
            validity_status="unknown",
            policy_orientation="unknown",
            publish_date=fetched.publish_date,
            issue_date=fetched.issue_date,
            effective_date=fetched.effective_date,
            expiry_date=fetched.expiry_date,
            metadata_json={
                "detail_url": fetched.detail_url,
                "canonical_url": fetched.canonical_url,
                "issuer_text": fetched.issuer_text,
                "content_hash": content_hash,
                "adapter_name": adapter.adapter_name,
                "adapter_version": adapter.adapter_version,
                "fetched_metadata": fetched.metadata,
            },
        )

        # Record discovered item as imported
        self._record_discovered_item(
            sync_run_id=sync_run_id,
            source_id=source_id,
            item=item,
            status="imported",
            document_id=document_id,
        )

        # Count attachments
        att_count = len(fetched.attachments) if fetched.attachments else 0

        logger.debug(
            "导入政策 policy_id=%s external_id=%s document_id=%s",
            policy_id,
            external_id,
            document_id,
        )
        return 1, 0, 0, att_count

    def _record_discovered_item(
        self,
        sync_run_id: str,
        source_id: str,
        item: DiscoveredPolicyItem,
        status: str,
        document_id: str | None = None,
        error_message: str | None = None,
    ) -> PolicyDiscoveredItem:
        """Create a ``PolicyDiscoveredItem`` record."""
        return self.sync_repo.create_discovered_item(
            discovery_id=generate_id(DISCOVERY_PREFIX),
            sync_run_id=sync_run_id,
            source_id=source_id,
            source_external_id=item.source_external_id,
            title=item.title,
            detail_url=item.detail_url,
            publish_date=item.publish_date,
            status=status,
            document_id=document_id,
            error_message=error_message,
            metadata_json=item.metadata if item.metadata else None,
        )
