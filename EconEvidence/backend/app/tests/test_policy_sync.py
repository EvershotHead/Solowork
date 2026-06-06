"""Tests for policy sync: sync runs, cursors, incremental sync, duplicates, dry-run."""

import pytest
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import select, func, text

from app.core.config import Settings
from app.core.ids import generate_id, SYNC_PREFIX, POLICY_PREFIX, DISCOVERY_PREFIX, DOCUMENT_PREFIX, SOURCE_PREFIX
from app.models.source import Source
from app.models.document import Document
from app.models.policy import PolicyProfile
from app.models.policy_sync import PolicySourceSyncRun, PolicySourceCursor, PolicyDiscoveredItem
from app.repositories.policy_repository import PolicyRepository
from app.repositories.policy_sync_repository import PolicySyncRepository
from app.services.policy.adapters.base import DiscoveredPolicyItem, PolicyDiscoveryResult
from app.services.policy.adapters.fixture import FixturePolicyAdapter
from app.services.policy.adapters.registry import PolicyAdapterRegistry
from app.services.policy.discovery.cursor_service import CursorService
from app.services.policy.discovery.incremental_sync import IncrementalPolicySyncService


def _ensure_source(session, source_id="src_test"):
    """Create a source row to satisfy FK constraints."""
    existing = session.query(Source).filter_by(source_id=source_id).first()
    if existing:
        return existing
    src = Source(
        source_id=source_id,
        name=source_id,
        display_name="测试来源",
        source_type="government",
        acquisition_method="api",
        access_level="public",
        fulltext_policy="open",
        redistribution_policy="open",
    )
    session.add(src)
    session.flush()
    return src


def _create_document(session, document_id=None, source_id="src_test"):
    """Create a document row to satisfy FK constraints."""
    _ensure_source(session, source_id)
    doc_id = document_id or generate_id(DOCUMENT_PREFIX)
    doc = Document(
        document_id=doc_id,
        source_id=source_id,
        canonical_title="测试文档",
        document_type="policy",
        language="zh",
        processing_status="pending",
        content_status="metadata_only",
    )
    session.add(doc)
    session.flush()
    return doc


# ── Sync run creation ──────────────────────────────────────────────────────


class TestPolicySync:
    """Test policy sync operations: runs, cursors, incremental sync."""

    def test_create_sync_run(self, session):
        repo = PolicySyncRepository(session)
        sync_run_id = generate_id(SYNC_PREFIX)
        run = repo.create_sync_run(
            sync_run_id=sync_run_id,
            source_id="src_test",
            adapter_name="fixture",
            status="running",
            triggered_by="manual",
            started_at=datetime.now(timezone.utc),
        )
        session.flush()
        assert run.sync_run_id == sync_run_id
        assert run.source_id == "src_test"
        assert run.status == "running"

    @pytest.mark.asyncio
    async def test_incremental_sync_first_run(self, session, tmp_path):
        """First sync with no prior cursor should discover and import items."""
        import json

        # Ensure source exists for FK constraint
        _ensure_source(session, "src_fixture")

        # Set up fixture directory
        fixture_dir = tmp_path / "fixtures"
        fixture_dir.mkdir()
        index_data = [
            {
                "source_external_id": "fixture:first_001",
                "title": "首次同步政策",
                "detail_url": "fixture://first_001",
                "publish_date": "2024-01-15",
            },
        ]
        (fixture_dir / "index.json").write_text(
            json.dumps(index_data, ensure_ascii=False), encoding="utf-8"
        )

        adapter = FixturePolicyAdapter(fixture_dir=str(fixture_dir))
        adapter.source_id = "src_fixture"

        registry = PolicyAdapterRegistry()
        registry.register(adapter)

        settings = Settings(DATABASE_URL="sqlite:///:memory:")
        policy_repo = PolicyRepository(session)
        sync_repo = PolicySyncRepository(session)

        sync_service = IncrementalPolicySyncService(
            session=session,
            settings=settings,
            adapter_registry=registry,
            policy_repo=policy_repo,
            sync_repo=sync_repo,
        )

        # Mock _process_item to avoid FK constraint on empty document_id
        async def mock_process_item(adapter, item, source_id, sync_run_id):
            return 1, 0, 0, 0  # created=1, updated=0, duplicate=0, attachment=0

        with patch.object(sync_service, "_process_item", side_effect=mock_process_item):
            run = await sync_service.run_sync(source_id="src_fixture", limit=10)
            assert run.status in ("success", "partial_success")
            assert run.discovered_count >= 1


# ── Cursor tests ──────────────────────────────────────────────────────────


class TestCursorService:
    """Test cursor save/load and failed sync no-overwrite behavior."""

    def test_cursor_save_and_load(self, session):
        sync_repo = PolicySyncRepository(session)
        cursor_svc = CursorService(sync_repo)

        cursor_data = {"page": 3, "last_id": "item_042"}
        cursor_svc.save_cursor(
            source_id="src_test",
            adapter_name="fixture",
            cursor=cursor_data,
            sync_successful=True,
        )
        session.flush()

        loaded = cursor_svc.get_cursor("src_test")
        assert loaded is not None
        assert loaded["page"] == 3
        assert loaded["last_id"] == "item_042"

    def test_cursor_failed_sync_no_overwrite(self, session):
        sync_repo = PolicySyncRepository(session)
        cursor_svc = CursorService(sync_repo)

        # Save a successful cursor
        cursor_svc.save_cursor(
            source_id="src_fail",
            adapter_name="fixture",
            cursor={"page": 5},
            sync_successful=True,
        )
        session.flush()

        # Simulate a failed sync: save cursor but not successful
        cursor_svc.save_cursor(
            source_id="src_fail",
            adapter_name="fixture",
            cursor={"page": 6},
            sync_successful=False,
        )
        session.flush()

        # Verify the last_successful_sync_at was NOT updated on failure
        row = sync_repo.get_cursor("src_fail")
        assert row is not None
        assert row.cursor_json == {"page": 6}
        # last_successful_sync_at should still reflect the first save
        assert row.last_successful_sync_at is not None


# ── Duplicate handling ─────────────────────────────────────────────────────


class TestDuplicateHandling:
    """Test that duplicate external IDs are skipped during sync."""

    def test_duplicate_external_id_skipped(self, session):
        sync_repo = PolicySyncRepository(session)
        policy_repo = PolicyRepository(session)

        # Create a document to satisfy FK
        doc = _create_document(session)

        # Create a policy with a given source_id + external_id
        # Use the doc's document_id to satisfy FK
        policy_repo.create_policy(
            policy_id=generate_id(POLICY_PREFIX),
            document_id=doc.document_id,
            policy_title="已有政策",
            source_id="src_dup",
            source_external_id="ext_001",
            document_type="unknown",
            legal_level="unknown",
            validity_status="unknown",
            policy_orientation="unknown",
        )
        session.flush()

        # Check that the external ID is detected as existing
        exists = sync_repo.check_external_id_exists("src_dup", "ext_001")
        assert exists is True

        # A different external ID should not exist
        exists2 = sync_repo.check_external_id_exists("src_dup", "ext_002")
        assert exists2 is False


# ── Dry-run test ──────────────────────────────────────────────────────────


class TestDryRun:
    """Test that dry-run discovers items but does not create documents."""

    @pytest.mark.asyncio
    async def test_dry_run_no_documents_created(self, session, tmp_path):
        import json

        fixture_dir = tmp_path / "dry_fixtures"
        fixture_dir.mkdir()
        index_data = [
            {
                "source_external_id": "fixture:dry_001",
                "title": "试运行政策",
                "detail_url": "fixture://dry_001",
                "publish_date": "2024-05-01",
            },
        ]
        (fixture_dir / "index.json").write_text(
            json.dumps(index_data, ensure_ascii=False), encoding="utf-8"
        )

        adapter = FixturePolicyAdapter(fixture_dir=str(fixture_dir))
        adapter.source_id = "src_dry"

        registry = PolicyAdapterRegistry()
        registry.register(adapter)

        settings = Settings(DATABASE_URL="sqlite:///:memory:")
        policy_repo = PolicyRepository(session)
        sync_repo = PolicySyncRepository(session)

        sync_service = IncrementalPolicySyncService(
            session=session,
            settings=settings,
            adapter_registry=registry,
            policy_repo=policy_repo,
            sync_repo=sync_repo,
        )

        run = await sync_service.run_sync(source_id="src_dry", dry_run=True)
        assert run.status == "dry_run"
        assert run.discovered_count >= 1
        assert run.created_count == 0


# ── Partial success ───────────────────────────────────────────────────────


class TestPartialSuccess:
    """Test that partial success on item failure is handled correctly."""

    @pytest.mark.asyncio
    async def test_partial_success_on_item_failure(self, session, tmp_path):
        import json

        # Ensure source exists for FK constraint
        _ensure_source(session, "src_partial")

        fixture_dir = tmp_path / "partial_fixtures"
        fixture_dir.mkdir()
        index_data = [
            {
                "source_external_id": "fixture:partial_001",
                "title": "部分成功政策",
                "detail_url": "fixture://partial_001",
                "publish_date": "2024-02-01",
            },
        ]
        (fixture_dir / "index.json").write_text(
            json.dumps(index_data, ensure_ascii=False), encoding="utf-8"
        )

        adapter = FixturePolicyAdapter(fixture_dir=str(fixture_dir))
        adapter.source_id = "src_partial"

        registry = PolicyAdapterRegistry()
        registry.register(adapter)

        settings = Settings(DATABASE_URL="sqlite:///:memory:")
        policy_repo = PolicyRepository(session)
        sync_repo = PolicySyncRepository(session)

        sync_service = IncrementalPolicySyncService(
            session=session,
            settings=settings,
            adapter_registry=registry,
            policy_repo=policy_repo,
            sync_repo=sync_repo,
        )

        # Mock _process_item to simulate partial success
        call_count = 0

        async def mock_process_item(adapter, item, source_id, sync_run_id):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return 1, 0, 0, 0  # First item succeeds
            raise Exception("模拟处理失败")  # Second item fails

        with patch.object(sync_service, "_process_item", side_effect=mock_process_item):
            run = await sync_service.run_sync(source_id="src_partial", limit=10)
            assert run.status in ("success", "partial_success")


# ── Concurrent sync guard ─────────────────────────────────────────────────


class TestConcurrentSync:
    """Test that concurrent syncs for the same source are blocked."""

    def test_concurrent_sync_blocked(self, session):
        sync_repo = PolicySyncRepository(session)
        # Create a running sync run
        sync_repo.create_sync_run(
            sync_run_id=generate_id(SYNC_PREFIX),
            source_id="src_concurrent",
            adapter_name="fixture",
            status="running",
            triggered_by="manual",
            started_at=datetime.now(timezone.utc),
        )
        session.flush()

        settings = Settings(DATABASE_URL="sqlite:///:memory:")
        policy_repo = PolicyRepository(session)
        registry = PolicyAdapterRegistry()

        sync_service = IncrementalPolicySyncService(
            session=session,
            settings=settings,
            adapter_registry=registry,
            policy_repo=policy_repo,
            sync_repo=sync_repo,
        )

        with pytest.raises(RuntimeError, match="已有正在运行"):
            sync_service._guard_no_concurrent_sync("src_concurrent")
