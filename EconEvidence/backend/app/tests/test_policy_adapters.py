"""Tests for policy source adapters: registry, fixture, generic, manual, SSRF."""

import pytest
from unittest.mock import patch, MagicMock

from app.services.policy.adapters.registry import PolicyAdapterRegistry
from app.services.policy.adapters.fixture import FixturePolicyAdapter
from app.services.policy.adapters.generic import GenericPolicySiteAdapter
from app.services.policy.adapters.manual import ManualPolicyImportAdapter
from app.services.policy.adapters.base import (
    DiscoveredPolicyItem,
    PolicyDiscoveryResult,
)
from app.core.security import is_url_allowed
from app.core.exceptions import SSRFBlockedError, UrlNotAllowedError


# ── Registry tests ─────────────────────────────────────────────────────────


class TestPolicyAdapterRegistry:
    """Test PolicyAdapterRegistry register/get/list operations."""

    def test_registry_register_and_get(self):
        registry = PolicyAdapterRegistry()
        adapter = FixturePolicyAdapter()
        registry.register(adapter)

        result = registry.get("fixture")
        assert result is not None
        assert result.adapter_name == "fixture"

    def test_registry_list_adapters(self):
        registry = PolicyAdapterRegistry()
        adapter = FixturePolicyAdapter()
        registry.register(adapter)

        adapters = registry.list_adapters()
        assert len(adapters) >= 1
        names = [a["adapter_name"] for a in adapters]
        assert "fixture" in names

        # Verify metadata keys
        info = next(a for a in adapters if a["adapter_name"] == "fixture")
        assert info["display_name"] == "测试夹具适配器"
        assert "version" in info
        assert "enabled" in info


# ── Fixture adapter tests ──────────────────────────────────────────────────


class TestFixturePolicyAdapter:
    """Test FixturePolicyAdapter discover/fetch_detail with fixture data."""

    @pytest.fixture
    def fixture_adapter(self, tmp_path):
        """Create a FixturePolicyAdapter with a temporary fixture directory."""
        import json

        fixture_dir = tmp_path / "policy_sources"
        fixture_dir.mkdir()

        # Create index.json
        index_data = [
            {
                "source_external_id": "fixture:test_001",
                "title": "测试政策文件一",
                "detail_url": "fixture://test_001",
                "publish_date": "2024-03-15",
                "issuer_text": "国务院",
                "document_number_text": "国发〔2024〕15号",
            },
            {
                "source_external_id": "fixture:test_002",
                "title": "测试政策文件二",
                "detail_url": "fixture://test_002",
                "publish_date": "2024-06-01",
                "issuer_text": "财政部",
                "document_number_text": "财税〔2024〕10号",
            },
        ]
        (fixture_dir / "index.json").write_text(
            json.dumps(index_data, ensure_ascii=False), encoding="utf-8"
        )

        # Create detail HTML for test_001
        detail_dir = fixture_dir / "detail"
        detail_dir.mkdir()
        (detail_dir / "test_001.html").write_text(
            "<html><body><h1>测试政策文件一</h1>"
            '<div class="content">这是测试政策正文内容，关于宏观经济调控。</div>'
            '<div class="issuer">国务院</div>'
            '<div class="attachment"><a href="/files/doc.pdf">附件.pdf</a></div>'
            "</body></html>",
            encoding="utf-8",
        )

        return FixturePolicyAdapter(fixture_dir=str(fixture_dir))

    @pytest.mark.asyncio
    async def test_fixture_adapter_discover(self, fixture_adapter):
        result = await fixture_adapter.discover()
        assert isinstance(result, PolicyDiscoveryResult)
        assert len(result.items) == 2
        assert result.items[0].title == "测试政策文件一"
        assert result.items[1].title == "测试政策文件二"

    @pytest.mark.asyncio
    async def test_fixture_adapter_fetch_detail(self, fixture_adapter):
        discovery = await fixture_adapter.discover()
        item = discovery.items[0]

        detail = await fixture_adapter.fetch_detail(item)
        assert detail.title == "测试政策文件一"
        assert detail.text_content is not None
        assert "宏观经济调控" in detail.text_content
        assert len(detail.attachments) >= 1


# ── Generic adapter tests ──────────────────────────────────────────────────


class TestGenericPolicySiteAdapter:
    """Test GenericPolicySiteAdapter config validation and selector checks."""

    def test_generic_adapter_config_validation(self):
        adapter = GenericPolicySiteAdapter()
        config = {
            "base_url": "https://example.gov.cn",
            "adapter_name": "test_generic",
            "display_name": "测试通用适配器",
            "list": {
                "url": "/policy/list.html",
                "item_selector": ".policy-list li",
                "title_selector": "a",
                "link_selector": "a",
                "date_selector": ".date",
            },
            "detail": {
                "title_selector": "h1.title",
                "content_selector": ".article-content",
                "issuer_selector": ".source",
            },
            "max_pages": 5,
            "max_items_per_sync": 200,
        }
        warnings = adapter.configure(config)
        assert adapter.adapter_name == "test_generic"
        assert adapter.config == config
        # No critical warnings
        assert not any("禁止" in w or "不允许" in w for w in warnings)

    def test_generic_adapter_invalid_selector(self):
        adapter = GenericPolicySiteAdapter()
        config = {
            "base_url": "https://example.gov.cn",
            "list": {
                "item_selector": "eval('malicious')",
            },
        }
        warnings = adapter.configure(config)
        assert any("禁止" in w for w in warnings)


# ── SSRF protection tests ─────────────────────────────────────────────────


class TestAdapterSSRFProtection:
    """Test that SSRF protection blocks localhost and private IPs."""

    def test_adapter_ssrf_blocked_localhost(self):
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://localhost/admin")

    def test_adapter_ssrf_blocked_private_ip(self):
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://192.168.1.1/admin")

    def test_adapter_ssrf_blocked_loopback(self):
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://127.0.0.1/admin")

    def test_adapter_ssrf_blocked_bad_scheme(self):
        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("ftp://example.com/file")

    def test_adapter_ssrf_allows_public(self):
        assert is_url_allowed("https://www.gov.cn/") is True


# ── Adapter disabled test ──────────────────────────────────────────────────


class TestAdapterSourceDisabled:
    """Test that disabled adapters are excluded from enabled list."""

    def test_adapter_source_disabled(self):
        registry = PolicyAdapterRegistry()
        adapter = FixturePolicyAdapter()
        adapter.enabled = False
        registry.register(adapter)

        enabled = registry.get_enabled_adapters()
        assert all(a.enabled for a in enabled)
        assert not any(a.adapter_name == "fixture" for a in enabled)


# ── Manual adapter tests ──────────────────────────────────────────────────


class TestManualPolicyImportAdapter:
    """Test ManualPolicyImportAdapter discover (empty) and fetch_url."""

    @pytest.mark.asyncio
    async def test_manual_adapter_discover_empty(self):
        adapter = ManualPolicyImportAdapter()
        result = await adapter.discover()
        assert len(result.items) == 0
        assert any("不支持自动发现" in w for w in result.warnings)

    @pytest.mark.asyncio
    async def test_manual_adapter_fetch_url(self):
        adapter = ManualPolicyImportAdapter()
        item = DiscoveredPolicyItem(
            source_external_id="manual:https://example.com/policy",
            title="测试手动导入",
            detail_url="https://example.com/policy",
        )
        # The fetch will fail (no real server), but should return gracefully
        result = await adapter.fetch_detail(item)
        assert result.title == "测试手动导入"
        assert result.detail_url == "https://example.com/policy"
