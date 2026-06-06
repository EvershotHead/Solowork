"""Policy adapter registry – manages adapter registration, lookup, and testing."""

from __future__ import annotations

import logging
import time

from app.core.config import get_settings

from .base import BasePolicySourceAdapter, PolicyAdapterTestResult

logger = logging.getLogger(__name__)


class PolicyAdapterRegistry:
    """Central registry for policy source adapters.

    Provides:
    - Adapter registration and lookup
    - Listing adapter metadata
    - Connectivity testing
    - Default adapter bootstrapping
    """

    def __init__(self) -> None:
        self._adapters: dict[str, BasePolicySourceAdapter] = {}

    # ── Registration ───────────────────────────────────────────────────────

    def register(self, adapter: BasePolicySourceAdapter) -> None:
        """Register an adapter instance.

        If an adapter with the same name already exists, it will be replaced.
        """
        name = adapter.adapter_name
        if name in self._adapters:
            logger.warning("覆盖已注册的适配器: %s", name)
        self._adapters[name] = adapter
        logger.info("注册适配器: %s (%s v%s)", name, adapter.display_name, adapter.adapter_version)

    def unregister(self, adapter_name: str) -> bool:
        """Remove a registered adapter by name.

        Returns True if the adapter was found and removed.
        """
        if adapter_name in self._adapters:
            del self._adapters[adapter_name]
            logger.info("注销适配器: %s", adapter_name)
            return True
        return False

    # ── Lookup ─────────────────────────────────────────────────────────────

    def get(self, adapter_name: str) -> BasePolicySourceAdapter | None:
        """Get a registered adapter by name.

        Returns None if no adapter is registered with the given name.
        """
        return self._adapters.get(adapter_name)

    def list_adapters(self) -> list[dict]:
        """List metadata for all registered adapters.

        Returns a list of dicts with adapter info suitable for API responses.
        """
        result: list[dict] = []
        for adapter in self._adapters.values():
            result.append(
                {
                    "adapter_name": adapter.adapter_name,
                    "display_name": adapter.display_name,
                    "source_id": adapter.source_id,
                    "description": adapter.description,
                    "version": adapter.adapter_version,
                    "enabled": adapter.enabled,
                    "supports_incremental_sync": adapter.supports_incremental_sync,
                    "supports_attachments": adapter.supports_attachments,
                }
            )
        return result

    def get_enabled_adapters(self) -> list[BasePolicySourceAdapter]:
        """Return all enabled adapters."""
        return [a for a in self._adapters.values() if a.enabled]

    # ── Testing ────────────────────────────────────────────────────────────

    async def test_adapter(self, adapter_name: str) -> PolicyAdapterTestResult:
        """Test connectivity for a specific adapter.

        Returns a PolicyAdapterTestResult with the test outcome.
        """
        adapter = self._adapters.get(adapter_name)
        if adapter is None:
            return PolicyAdapterTestResult(
                adapter_name=adapter_name,
                status="failed",
                message=f"适配器 '{adapter_name}' 未注册",
            )

        try:
            start = time.monotonic()
            result = await adapter.test_connection()
            elapsed_ms = int((time.monotonic() - start) * 1000)
            result.latency_ms = elapsed_ms
            return result
        except Exception as exc:
            return PolicyAdapterTestResult(
                adapter_name=adapter_name,
                status="failed",
                message=f"测试连接时发生异常: {exc}",
            )

    async def test_all_adapters(self) -> list[PolicyAdapterTestResult]:
        """Test connectivity for all registered adapters.

        Returns a list of test results.
        """
        results: list[PolicyAdapterTestResult] = []
        for name in self._adapters:
            result = await self.test_adapter(name)
            results.append(result)
        return results

    # ── Default adapters ───────────────────────────────────────────────────

    def register_default_adapters(self, settings=None) -> None:
        """Register the built-in default adapters.

        Args:
            settings: Optional Settings instance. If None, get_settings() is used.
        """
        if settings is None:
            settings = get_settings()

        # Import here to avoid circular imports
        from .fixture import FixturePolicyAdapter
        from .generic import GenericPolicySiteAdapter
        from .gov_cn import GovCNPolicyAdapter
        from .manual import ManualPolicyImportAdapter
        from .ndrc import NDRCPolicyAdapter
        from .pboc import PBOCPolicyAdapter

        # Government website adapters
        self.register(GovCNPolicyAdapter())
        self.register(PBOCPolicyAdapter())
        self.register(NDRCPolicyAdapter())

        # Generic configuration-driven adapter
        self.register(GenericPolicySiteAdapter())

        # Testing / manual adapters
        self.register(FixturePolicyAdapter())
        self.register(ManualPolicyImportAdapter())

        logger.info("已注册 %d 个默认适配器", len(self._adapters))
