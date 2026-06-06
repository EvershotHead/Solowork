"""PolicyFetchService – fetch policy pages and attachments with SSRF protection."""

from __future__ import annotations

import logging

import httpx

from app.core.config import Settings
from app.core.security import is_url_allowed

logger = logging.getLogger(__name__)


class PolicyFetchService:
    """Fetch HTML pages and binary attachments for policy documents.

    All requests go through SSRF protection via :func:`is_url_allowed`.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: httpx.AsyncClient | None = None

    # ── HTTP client lifecycle ──────────────────────────────────────────────

    def _get_client(self) -> httpx.AsyncClient:
        """Return a lazily-created httpx async client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.settings.POLICY_FETCH_TIMEOUT_SECONDS,
                follow_redirects=True,
                max_redirects=self.settings.POLICY_FETCH_MAX_REDIRECTS,
                headers={
                    "User-Agent": self.settings.POLICY_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    # ── Page fetch ─────────────────────────────────────────────────────────

    async def fetch_page(self, url: str) -> tuple[str | None, list[str]]:
        """Fetch an HTML page and return ``(html_content, warnings)``.

        Returns ``(None, warnings)`` on any failure.
        """
        warnings: list[str] = []

        # SSRF protection
        try:
            is_url_allowed(url)
        except Exception as exc:
            warnings.append(f"URL被SSRF保护拦截: {url} – {exc}")
            return None, warnings

        client = self._get_client()
        try:
            response = await client.get(url)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "application/xhtml" not in content_type:
                warnings.append(f"非HTML内容类型: {content_type} (URL: {url})")

            max_bytes = self.settings.POLICY_FETCH_MAX_HTML_SIZE_MB * 1024 * 1024
            if len(response.content) > max_bytes:
                warnings.append(
                    f"响应超过大小限制 {self.settings.POLICY_FETCH_MAX_HTML_SIZE_MB}MB (URL: {url})"
                )
                return None, warnings

            return response.text, warnings

        except httpx.HTTPStatusError as exc:
            warnings.append(f"HTTP {exc.response.status_code} 错误 (URL: {url})")
            return None, warnings
        except httpx.TimeoutException:
            warnings.append(f"请求超时 (URL: {url})")
            return None, warnings
        except httpx.RequestError as exc:
            warnings.append(f"请求失败 (URL: {url}): {exc}")
            return None, warnings
        except Exception as exc:
            warnings.append(f"未知错误 (URL: {url}): {exc}")
            return None, warnings

    # ── Attachment fetch ───────────────────────────────────────────────────

    async def fetch_attachment(
        self,
        url: str,
        max_size_mb: int = 100,
    ) -> tuple[bytes | None, str | None, list[str]]:
        """Fetch a binary attachment and return ``(content, content_type, warnings)``.

        *max_size_mb* defaults to the project setting
        ``POLICY_ATTACHMENT_MAX_SIZE_MB``.
        """
        warnings: list[str] = []
        effective_max = max_size_mb or self.settings.POLICY_ATTACHMENT_MAX_SIZE_MB

        # SSRF protection
        try:
            is_url_allowed(url)
        except Exception as exc:
            warnings.append(f"附件URL被SSRF保护拦截: {url} – {exc}")
            return None, None, warnings

        client = self._get_client()
        try:
            response = await client.get(url)
            response.raise_for_status()

            max_bytes = effective_max * 1024 * 1024
            if len(response.content) > max_bytes:
                warnings.append(
                    f"附件超过大小限制 {effective_max}MB (URL: {url})"
                )
                return None, None, warnings

            content_type = response.headers.get("content-type")
            return response.content, content_type, warnings

        except httpx.HTTPStatusError as exc:
            warnings.append(f"附件HTTP {exc.response.status_code} 错误 (URL: {url})")
            return None, None, warnings
        except httpx.TimeoutException:
            warnings.append(f"附件请求超时 (URL: {url})")
            return None, None, warnings
        except httpx.RequestError as exc:
            warnings.append(f"附件请求失败 (URL: {url}): {exc}")
            return None, None, warnings
        except Exception as exc:
            warnings.append(f"附件未知错误 (URL: {url}): {exc}")
            return None, None, warnings
