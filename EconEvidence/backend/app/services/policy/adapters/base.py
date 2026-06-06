"""Base classes and data models for policy source adapters."""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod
from datetime import date
from typing import Any
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.security import is_url_allowed

logger = logging.getLogger(__name__)


# ── Data models ────────────────────────────────────────────────────────────


class PolicyAttachmentCandidate(BaseModel):
    """A candidate attachment found on a policy detail page."""

    url: str
    file_name: str | None = None
    mime_type: str | None = None
    attachment_type: str = "unknown"


class DiscoveredPolicyItem(BaseModel):
    """A policy item discovered during the discovery phase."""

    source_external_id: str
    title: str
    detail_url: str
    publish_date: date | None = None
    issuer_text: str | None = None
    document_number_text: str | None = None
    document_type_hint: str | None = None
    attachment_urls: list[str] = []
    metadata: dict = {}


class FetchedPolicyDocument(BaseModel):
    """A fully fetched policy document with content and metadata."""

    source_external_id: str
    title: str
    detail_url: str
    canonical_url: str | None = None
    html_content: str | None = None
    text_content: str | None = None
    issuer_text: str | None = None
    document_number_text: str | None = None
    publish_date: date | None = None
    issue_date: date | None = None
    effective_date: date | None = None
    expiry_date: date | None = None
    attachments: list[PolicyAttachmentCandidate] = []
    metadata: dict = {}
    warnings: list[str] = []


class PolicyDiscoveryResult(BaseModel):
    """Result of a policy discovery operation."""

    items: list[DiscoveredPolicyItem]
    next_cursor: dict | None = None
    has_more: bool = False
    warnings: list[str] = []


class PolicyAdapterTestResult(BaseModel):
    """Result of testing an adapter's connectivity."""

    adapter_name: str
    status: str  # success, failed, blocked
    latency_ms: int | None = None
    discovered_count: int = 0
    message: str | None = None
    warnings: list[str] = []


# ── Base adapter ───────────────────────────────────────────────────────────


class BasePolicySourceAdapter(ABC):
    """Abstract base class for all policy source adapters.

    Subclasses must implement:
    - discover(): find policy items from the source
    - fetch_detail(): fetch full content for a discovered item
    - test_connection(): verify connectivity to the source
    """

    adapter_name: str = "base"
    adapter_version: str = "0.1.0"
    source_id: str | None = None
    display_name: str = ""
    description: str = ""
    supports_incremental_sync: bool = True
    supports_attachments: bool = True
    enabled: bool = True

    def __init__(self) -> None:
        self._settings = get_settings()
        self._http_client: httpx.AsyncClient | None = None

    # ── HTTP helpers ───────────────────────────────────────────────────────

    def _get_http_client(self) -> httpx.AsyncClient:
        """Return a lazily-created httpx async client with project defaults."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                timeout=self._settings.POLICY_FETCH_TIMEOUT_SECONDS,
                follow_redirects=True,
                max_redirects=self._settings.POLICY_FETCH_MAX_REDIRECTS,
                headers={
                    "User-Agent": self._settings.POLICY_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
            )
        return self._http_client

    async def _fetch_url(self, url: str) -> tuple[str | None, str, list[str]]:
        """Fetch a URL with SSRF protection.

        Returns (html_content, final_url, warnings).
        Returns (None, url, warnings) on failure.
        """
        warnings: list[str] = []

        # SSRF protection
        try:
            is_url_allowed(url)
        except Exception as exc:
            warnings.append(f"URL被SSRF保护拦截: {url} – {exc}")
            return None, url, warnings

        client = self._get_http_client()
        try:
            response = await client.get(url)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                warnings.append(
                    f"非HTML内容类型: {content_type} (URL: {url})"
                )

            max_bytes = self._settings.POLICY_FETCH_MAX_HTML_SIZE_MB * 1024 * 1024
            if len(response.content) > max_bytes:
                warnings.append(
                    f"响应超过大小限制 {self._settings.POLICY_FETCH_MAX_HTML_SIZE_MB}MB (URL: {url})"
                )
                return None, str(response.url), warnings

            html = response.text
            final_url = str(response.url)
            return html, final_url, warnings

        except httpx.HTTPStatusError as exc:
            warnings.append(
                f"HTTP {exc.response.status_code} 错误 (URL: {url})"
            )
            return None, url, warnings
        except httpx.TimeoutException:
            warnings.append(f"请求超时 (URL: {url})")
            return None, url, warnings
        except httpx.RequestError as exc:
            warnings.append(f"请求失败 (URL: {url}): {exc}")
            return None, url, warnings
        except Exception as exc:
            warnings.append(f"未知错误 (URL: {url}): {exc}")
            return None, url, warnings

    async def close(self) -> None:
        """Close the HTTP client if it was created."""
        if self._http_client is not None and not self._http_client.is_closed:
            await self._http_client.aclose()
            self._http_client = None

    # ── Abstract methods ───────────────────────────────────────────────────

    @abstractmethod
    async def discover(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        cursor: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> PolicyDiscoveryResult:
        """Discover policy items from the source.

        Args:
            date_from: Only discover items published on or after this date.
            date_to: Only discover items published on or before this date.
            cursor: Pagination cursor from a previous discovery result.
            limit: Maximum number of items to return.

        Returns:
            A PolicyDiscoveryResult with discovered items and pagination info.
        """
        ...

    @abstractmethod
    async def fetch_detail(
        self,
        discovered_item: DiscoveredPolicyItem,
    ) -> FetchedPolicyDocument:
        """Fetch full content for a discovered policy item.

        Args:
            discovered_item: The item to fetch details for.

        Returns:
            A FetchedPolicyDocument with full content and metadata.
        """
        ...

    @abstractmethod
    async def test_connection(self) -> PolicyAdapterTestResult:
        """Test connectivity to the policy source.

        Returns:
            A PolicyAdapterTestResult indicating the connection status.
        """
        ...

    # ── Utility methods ────────────────────────────────────────────────────

    def normalize_url(self, url: str) -> str:
        """Normalize URL by removing fragments and trailing slashes."""
        parsed = urlparse(url)
        # Remove fragment
        path = parsed.path.rstrip("/") or "/"
        normalized = f"{parsed.scheme}://{parsed.netloc}{path}"
        if parsed.query:
            normalized += f"?{parsed.query}"
        return normalized

    def build_external_id(self, item: DiscoveredPolicyItem) -> str:
        """Build a unique external ID from a discovered item."""
        return f"{self.adapter_name}:{item.detail_url}"

    @staticmethod
    def _parse_chinese_date(text: str | None) -> date | None:
        """Parse common Chinese date formats into a date object.

        Supported formats:
        - 2024年1月15日
        - 2024-01-15
        - 2024/01/15
        - 20240115
        """
        if not text:
            return None

        text = text.strip()

        # 2024年1月15日
        m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None

        # 2024-01-15 or 2024/01/15
        m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None

        # 20240115
        m = re.match(r"^(\d{4})(\d{2})(\d{2})$", text)
        if m:
            try:
                return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None

        return None

    @staticmethod
    def _make_absolute_url(base_url: str, href: str) -> str:
        """Resolve a potentially relative URL against a base URL."""
        if not href:
            return base_url
        if href.startswith(("http://", "https://")):
            return href
        parsed_base = urlparse(base_url)
        origin = f"{parsed_base.scheme}://{parsed_base.netloc}"
        if href.startswith("/"):
            return origin + href
        # Relative path
        base_path = parsed_base.path.rsplit("/", 1)[0]
        return origin + base_path + "/" + href
