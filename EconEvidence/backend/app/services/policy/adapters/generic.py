"""GenericPolicySiteAdapter – 配置驱动的通用政策网站适配器."""

from __future__ import annotations

import logging
import time
from datetime import date
from typing import Any

from bs4 import BeautifulSoup, Tag

from .base import (
    BasePolicySourceAdapter,
    DiscoveredPolicyItem,
    FetchedPolicyDocument,
    PolicyAdapterTestResult,
    PolicyAttachmentCandidate,
    PolicyDiscoveryResult,
)

logger = logging.getLogger(__name__)

# Allowed config keys for security validation
_ALLOWED_CONFIG_KEYS: frozenset[str] = frozenset({
    "base_url",
    "adapter_name",
    "display_name",
    "description",
    "list",
    "detail",
    "max_pages",
    "max_items_per_sync",
    "dry_run",
    "fixture_html",
})

_ALLOWED_LIST_KEYS: frozenset[str] = frozenset({
    "url",
    "item_selector",
    "title_selector",
    "link_selector",
    "date_selector",
    "issuer_selector",
    "next_page_selector",
})

_ALLOWED_DETAIL_KEYS: frozenset[str] = frozenset({
    "title_selector",
    "issuer_selector",
    "document_number_selector",
    "publish_date_selector",
    "issue_date_selector",
    "effective_date_selector",
    "content_selector",
    "attachment_selector",
    "canonical_url_selector",
})

# Patterns that must never appear in selectors (no JS execution, no arbitrary Python)
_FORBIDDEN_SELECTOR_PATTERNS: frozenset[str] = frozenset({
    "eval(",
    "exec(",
    "__import__",
    "subprocess",
    "os.system",
    "os.popen",
    "open(",
    "compile(",
})


class GenericPolicySiteAdapter(BasePolicySourceAdapter):
    """配置驱动的通用政策网站适配器.

    通过 YAML/JSON 配置字典定义 CSS 选择器来适配不同政策网站。
    不支持任意 Python 代码或 Shell 执行，确保安全。

    配置示例::

        {
            "base_url": "https://example.gov.cn",
            "adapter_name": "example_gov",
            "display_name": "示例政府网",
            "list": {
                "url": "/policy/list.html",
                "item_selector": ".policy-list li",
                "title_selector": "a",
                "link_selector": "a",
                "date_selector": ".date",
                "next_page_selector": "a.next"
            },
            "detail": {
                "title_selector": "h1.title",
                "content_selector": ".article-content",
                "issuer_selector": ".source",
                "publish_date_selector": ".publish-date",
                "attachment_selector": ".attachment a"
            },
            "max_pages": 5,
            "max_items_per_sync": 200
        }
    """

    adapter_name: str = "generic"
    adapter_version: str = "0.1.0"
    display_name: str = "通用政策网站"
    description: str = "配置驱动的通用政策网站适配器"
    supports_incremental_sync: bool = True
    supports_attachments: bool = True
    enabled: bool = True

    def __init__(self, config: dict | None = None) -> None:
        super().__init__()
        self._config: dict = {}
        self._dry_run: bool = False
        self._fixture_html: dict[str, str] = {}

        if config is not None:
            self.configure(config)

    def configure(self, config: dict) -> list[str]:
        """配置适配器，验证配置安全性.

        Returns a list of validation warnings.
        """
        warnings = self._validate_config(config)
        if warnings and any("禁止" in w or "不允许" in w for w in warnings):
            logger.error("配置验证失败: %s", warnings)
            return warnings

        self._config = config

        # Override adapter metadata from config
        if "adapter_name" in config:
            self.adapter_name = config["adapter_name"]
        if "display_name" in config:
            self.display_name = config["display_name"]
        if "description" in config:
            self.description = config["description"]

        # Dry run mode
        self._dry_run = config.get("dry_run", False)

        # Fixture HTML for testing
        self._fixture_html = config.get("fixture_html", {})

        return warnings

    @property
    def config(self) -> dict:
        """Return the current configuration."""
        return self._config

    # ── Config validation ──────────────────────────────────────────────────

    @staticmethod
    def _validate_config(config: dict) -> list[str]:
        """验证配置字典的安全性.

        - 不允许任意 Python 代码
        - 不允许 Shell 执行
        - 所有选择器必须是合法的 CSS 选择器
        - base_url 必须是合法的 HTTP(S) URL
        """
        warnings: list[str] = []

        if not isinstance(config, dict):
            warnings.append("配置必须是字典类型")
            return warnings

        # Check for unknown top-level keys
        unknown_keys = set(config.keys()) - _ALLOWED_CONFIG_KEYS
        if unknown_keys:
            warnings.append(f"未知的配置键: {unknown_keys}")

        # Validate base_url
        base_url = config.get("base_url", "")
        if base_url:
            if not isinstance(base_url, str):
                warnings.append("base_url 必须是字符串")
            elif not base_url.startswith(("http://", "https://")):
                warnings.append("base_url 必须以 http:// 或 https:// 开头")

        # Validate list config
        list_config = config.get("list", {})
        if list_config:
            if not isinstance(list_config, dict):
                warnings.append("list 配置必须是字典类型")
            else:
                unknown_list_keys = set(list_config.keys()) - _ALLOWED_LIST_KEYS
                if unknown_list_keys:
                    warnings.append(f"list 配置中未知的键: {unknown_list_keys}")

        # Validate detail config
        detail_config = config.get("detail", {})
        if detail_config:
            if not isinstance(detail_config, dict):
                warnings.append("detail 配置必须是字典类型")
            else:
                unknown_detail_keys = set(detail_config.keys()) - _ALLOWED_DETAIL_KEYS
                if unknown_detail_keys:
                    warnings.append(f"detail 配置中未知的键: {unknown_detail_keys}")

        # Validate all selectors for forbidden patterns
        all_selectors = _collect_selectors(config)
        for key, selector in all_selectors:
            if not isinstance(selector, str):
                warnings.append(f"选择器 '{key}' 必须是字符串")
                continue
            for pattern in _FORBIDDEN_SELECTOR_PATTERNS:
                if pattern in selector:
                    warnings.append(
                        f"选择器 '{key}' 包含禁止的模式 '{pattern}'，不允许执行任意代码"
                    )

        # Validate numeric limits
        max_pages = config.get("max_pages")
        if max_pages is not None:
            if not isinstance(max_pages, int) or max_pages < 1:
                warnings.append("max_pages 必须是正整数")
            elif max_pages > 100:
                warnings.append("max_pages 不应超过100")

        max_items = config.get("max_items_per_sync")
        if max_items is not None:
            if not isinstance(max_items, int) or max_items < 1:
                warnings.append("max_items_per_sync 必须是正整数")
            elif max_items > 5000:
                warnings.append("max_items_per_sync 不应超过5000")

        return warnings

    # ── Discover ───────────────────────────────────────────────────────────

    async def discover(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        cursor: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> PolicyDiscoveryResult:
        """根据配置发现政策条目. """
        warnings: list[str] = []

        if not self._config:
            warnings.append("适配器未配置")
            return PolicyDiscoveryResult(items=[], warnings=warnings)

        if self._dry_run:
            warnings.append("试运行模式：不会实际发送请求")
            return PolicyDiscoveryResult(items=[], warnings=warnings)

        items: list[DiscoveredPolicyItem] = []
        page = 1
        if cursor and "page" in cursor:
            page = cursor["page"]

        max_pages = self._config.get("max_pages", self._settings.POLICY_MAX_DISCOVERY_PAGES)
        max_items = self._config.get("max_items_per_sync", self._settings.POLICY_MAX_ITEMS_PER_SYNC)
        effective_limit = min(limit, max_items)

        list_config = self._config.get("list", {})
        base_url = self._config.get("base_url", "")
        list_url_path = list_config.get("url", "")
        list_url = self._make_absolute_url(base_url, list_url_path) if list_url_path else base_url

        pages_fetched = 0

        while pages_fetched < max_pages and len(items) < effective_limit:
            page_url = self._build_page_url(list_url, page)
            html, final_url, fetch_warnings = await self._fetch_page(page_url)
            warnings.extend(fetch_warnings)

            if html is None:
                warnings.append(f"无法获取列表页 (页码: {page})")
                break

            page_items, has_more = self._parse_list_page(html, final_url, list_config)
            items.extend(page_items)
            pages_fetched += 1

            if not has_more:
                break

            if len(items) >= effective_limit:
                items = items[:effective_limit]
                break

            page += 1

        if date_from or date_to:
            items = self._filter_by_date(items, date_from, date_to)

        next_cursor = None
        if pages_fetched >= max_pages or len(items) >= effective_limit:
            next_cursor = {"page": page + 1}

        return PolicyDiscoveryResult(
            items=items,
            next_cursor=next_cursor,
            has_more=next_cursor is not None,
            warnings=warnings,
        )

    # ── Fetch detail ───────────────────────────────────────────────────────

    async def fetch_detail(
        self,
        discovered_item: DiscoveredPolicyItem,
    ) -> FetchedPolicyDocument:
        """根据配置抓取政策详情. """
        warnings: list[str] = []
        detail_url = discovered_item.detail_url

        if self._dry_run:
            warnings.append("试运行模式：不会实际发送请求")
            return FetchedPolicyDocument(
                source_external_id=self.build_external_id(discovered_item),
                title=discovered_item.title,
                detail_url=detail_url,
                warnings=warnings,
            )

        html, final_url, fetch_warnings = await self._fetch_page(detail_url)
        warnings.extend(fetch_warnings)

        if html is None:
            return FetchedPolicyDocument(
                source_external_id=self.build_external_id(discovered_item),
                title=discovered_item.title,
                detail_url=detail_url,
                warnings=warnings,
            )

        detail_config = self._config.get("detail", {})

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        title = self._extract_with_selector(
            soup, detail_config.get("title_selector"), "text"
        ) or discovered_item.title

        text_content = self._extract_with_selector(
            soup, detail_config.get("content_selector"), "text"
        )
        html_content = self._extract_with_selector(
            soup, detail_config.get("content_selector"), "html"
        )

        issuer = self._extract_with_selector(
            soup, detail_config.get("issuer_selector"), "text"
        )
        doc_number = self._extract_with_selector(
            soup, detail_config.get("document_number_selector"), "text"
        )

        publish_date_str = self._extract_with_selector(
            soup, detail_config.get("publish_date_selector"), "text"
        )
        publish_date = self._parse_chinese_date(publish_date_str) if publish_date_str else None

        issue_date_str = self._extract_with_selector(
            soup, detail_config.get("issue_date_selector"), "text"
        )
        issue_date = self._parse_chinese_date(issue_date_str) if issue_date_str else None

        effective_date_str = self._extract_with_selector(
            soup, detail_config.get("effective_date_selector"), "text"
        )
        effective_date = self._parse_chinese_date(effective_date_str) if effective_date_str else None

        canonical_url = self._extract_with_selector(
            soup, detail_config.get("canonical_url_selector"), "attr:href"
        ) or final_url

        attachments = self._extract_attachments_generic(
            soup, final_url, detail_config.get("attachment_selector", "")
        )

        return FetchedPolicyDocument(
            source_external_id=self.build_external_id(discovered_item),
            title=title,
            detail_url=detail_url,
            canonical_url=canonical_url,
            html_content=html_content,
            text_content=text_content,
            issuer_text=issuer or discovered_item.issuer_text,
            document_number_text=doc_number,
            publish_date=publish_date or discovered_item.publish_date,
            issue_date=issue_date,
            effective_date=effective_date,
            attachments=attachments,
            metadata={
                "adapter": self.adapter_name,
                "adapter_version": self.adapter_version,
                "fetch_url": final_url,
            },
            warnings=warnings,
        )

    # ── Test connection ────────────────────────────────────────────────────

    async def test_connection(self) -> PolicyAdapterTestResult:
        """测试与配置网站的连接. """
        if not self._config:
            return PolicyAdapterTestResult(
                adapter_name=self.adapter_name,
                status="failed",
                message="适配器未配置",
            )

        base_url = self._config.get("base_url", "")
        if not base_url:
            return PolicyAdapterTestResult(
                adapter_name=self.adapter_name,
                status="failed",
                message="未配置 base_url",
            )

        start = time.monotonic()
        html, _, warnings = await self._fetch_page(base_url)
        elapsed_ms = int((time.monotonic() - start) * 1000)

        if html is not None:
            return PolicyAdapterTestResult(
                adapter_name=self.adapter_name,
                status="success",
                latency_ms=elapsed_ms,
                message="连接成功",
                warnings=warnings,
            )
        else:
            return PolicyAdapterTestResult(
                adapter_name=self.adapter_name,
                status="failed",
                latency_ms=elapsed_ms,
                message=f"无法连接到 {base_url}",
                warnings=warnings,
            )

    # ── Internal helpers ───────────────────────────────────────────────────

    async def _fetch_page(
        self, url: str
    ) -> tuple[str | None, str, list[str]]:
        """Fetch a page, using fixture HTML if available. """
        # Check for fixture HTML first
        if url in self._fixture_html:
            return self._fixture_html[url], url, []

        return await self._fetch_url(url)

    @staticmethod
    def _build_page_url(base_list_url: str, page: int) -> str:
        """构建分页URL. """
        if page <= 1:
            return base_list_url
        # Common patterns: index_{page}.html or ?page={page}
        if "?" in base_list_url:
            return f"{base_list_url}&page={page}"
        return f"{base_list_url.rstrip('/')}index_{page}.html"

    def _parse_list_page(
        self,
        html: str,
        base_url: str,
        list_config: dict,
    ) -> tuple[list[DiscoveredPolicyItem], bool]:
        """根据配置解析列表页. """
        items: list[DiscoveredPolicyItem] = []
        has_more = False

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        item_selector = list_config.get("item_selector", "li")
        item_elements = soup.select(item_selector)

        for element in item_elements:
            try:
                item = self._parse_list_item_generic(element, base_url, list_config)
                if item is not None:
                    items.append(item)
            except Exception as exc:
                logger.debug("解析列表项失败: %s", exc)
                continue

        # Check for next page
        next_page_selector = list_config.get("next_page_selector", "")
        if next_page_selector:
            next_link = soup.select_one(next_page_selector)
            if next_link:
                has_more = True
        elif items:
            has_more = True

        return items, has_more

    def _parse_list_item_generic(
        self,
        element: Tag,
        base_url: str,
        list_config: dict,
    ) -> DiscoveredPolicyItem | None:
        """根据配置解析单个列表项. """
        # Extract title
        title_selector = list_config.get("title_selector", "a")
        title_el = element.select_one(title_selector) if title_selector else element.find("a")
        if not title_el:
            return None
        title = title_el.get_text(strip=True)
        if not title:
            return None

        # Extract link
        link_selector = list_config.get("link_selector", "a")
        link_el = element.select_one(link_selector) if link_selector else title_el
        if not link_el:
            return None

        href = link_el.get("href", "") if link_el.name == "a" else ""
        if not href:
            # Try finding an <a> tag within the element
            a_tag = element.find("a", href=True)
            if a_tag:
                href = a_tag.get("href", "")
            else:
                return None

        detail_url = self._make_absolute_url(base_url, href)

        # Extract date
        publish_date: date | None = None
        date_selector = list_config.get("date_selector", "")
        if date_selector:
            date_el = element.select_one(date_selector)
            if date_el:
                date_text = date_el.get_text(strip=True)
                publish_date = self._parse_chinese_date(date_text)

        # Extract issuer
        issuer_text: str | None = None
        issuer_selector = list_config.get("issuer_selector", "")
        if issuer_selector:
            issuer_el = element.select_one(issuer_selector)
            if issuer_el:
                issuer_text = issuer_el.get_text(strip=True)

        external_id = f"{self.adapter_name}:{detail_url}"

        return DiscoveredPolicyItem(
            source_external_id=external_id,
            title=title,
            detail_url=detail_url,
            publish_date=publish_date,
            issuer_text=issuer_text,
            metadata={"list_page_source": base_url},
        )

    @staticmethod
    def _extract_with_selector(
        soup: BeautifulSoup,
        selector: str | None,
        extract_type: str = "text",
    ) -> str | None:
        """使用 CSS 选择器提取内容.

        Args:
            soup: BeautifulSoup 对象
            selector: CSS 选择器
            extract_type: 提取类型 - "text", "html", 或 "attr:xxx"
        """
        if not selector:
            return None

        tag = soup.select_one(selector)
        if not tag:
            return None

        if extract_type == "text":
            return tag.get_text(strip=True)
        elif extract_type == "html":
            return str(tag)
        elif extract_type.startswith("attr:"):
            attr_name = extract_type[5:]
            return tag.get(attr_name)  # type: ignore[return-value]
        return None

    @staticmethod
    def _extract_attachments_generic(
        soup: BeautifulSoup,
        base_url: str,
        attachment_selector: str,
    ) -> list[PolicyAttachmentCandidate]:
        """使用配置的选择器提取附件. """
        if not attachment_selector:
            return []

        attachments: list[PolicyAttachmentCandidate] = []
        links = soup.select(attachment_selector)

        for link in links:
            href = link.get("href", "")
            if not href or href.startswith(("javascript:", "#", "mailto:")):
                continue

            url = BasePolicySourceAdapter._make_absolute_url(base_url, href)
            file_name = link.get_text(strip=True) or None
            mime_type = None
            if href.endswith(".pdf"):
                mime_type = "application/pdf"
            elif href.endswith(".doc") or href.endswith(".docx"):
                mime_type = "application/msword"
            elif href.endswith(".xls") or href.endswith(".xlsx"):
                mime_type = "application/vnd.ms-excel"

            attachments.append(
                PolicyAttachmentCandidate(
                    url=url,
                    file_name=file_name,
                    mime_type=mime_type,
                    attachment_type="attachment",
                )
            )

        return attachments

    @staticmethod
    def _filter_by_date(
        items: list[DiscoveredPolicyItem],
        date_from: date | None,
        date_to: date | None,
    ) -> list[DiscoveredPolicyItem]:
        """Filter items by date range. """
        filtered: list[DiscoveredPolicyItem] = []
        for item in items:
            if item.publish_date is None:
                if date_from is None and date_to is None:
                    filtered.append(item)
                continue
            if date_from and item.publish_date < date_from:
                continue
            if date_to and item.publish_date > date_to:
                continue
            filtered.append(item)
        return filtered


# ── Config validation helpers ──────────────────────────────────────────────


def _collect_selectors(config: dict) -> list[tuple[str, str]]:
    """Collect all CSS selectors from the config for validation.

    Returns list of (key_path, selector_value) tuples.
    """
    selectors: list[tuple[str, str]] = []

    list_config = config.get("list", {})
    if isinstance(list_config, dict):
        for key in _ALLOWED_LIST_KEYS:
            if key in list_config and key.endswith("_selector"):
                selectors.append((f"list.{key}", list_config[key]))

    detail_config = config.get("detail", {})
    if isinstance(detail_config, dict):
        for key in _ALLOWED_DETAIL_KEYS:
            if key in detail_config and key.endswith("_selector"):
                selectors.append((f"detail.{key}", detail_config[key]))

    return selectors
