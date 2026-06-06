"""NDRCPolicyAdapter – 国家发改委 (www.ndrc.gov.cn) 政策源适配器."""

from __future__ import annotations

import logging
import re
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

_NDRC_BASE = "https://www.ndrc.gov.cn"
_NDRC_POLICY_LIST = "https://www.ndrc.gov.cn/xxgk/zcfb/"
_NDRC_FAGUI_LIST = "https://www.ndrc.gov.cn/xxgk/zcfb/fzgh/"


class NDRCPolicyAdapter(BasePolicySourceAdapter):
    """国家发改委 (www.ndrc.gov.cn) 政策源适配器.

    从发改委官网抓取产业政策、发展规划等政策文件。
    """

    adapter_name: str = "ndrc"
    adapter_version: str = "0.1.0"
    display_name: str = "国家发改委"
    description: str = "从 www.ndrc.gov.cn 抓取发改委发布的产业政策、发展规划等"
    supports_incremental_sync: bool = True
    supports_attachments: bool = True
    enabled: bool = True

    # ── Discover ───────────────────────────────────────────────────────────

    async def discover(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        cursor: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> PolicyDiscoveryResult:
        """从发改委官网发现政策条目. """
        warnings: list[str] = []
        items: list[DiscoveredPolicyItem] = []

        page = 1
        if cursor and "page" in cursor:
            page = cursor["page"]

        list_type = "policy"
        if cursor and "list_type" in cursor:
            list_type = cursor["list_type"]

        list_urls = self._get_list_urls(list_type)
        max_pages = self._settings.POLICY_MAX_DISCOVERY_PAGES
        pages_fetched = 0

        for list_url in list_urls:
            current_page = page
            while pages_fetched < max_pages and len(items) < limit:
                page_url = self._build_page_url(list_url, current_page)
                html, final_url, fetch_warnings = await self._fetch_url(page_url)
                warnings.extend(fetch_warnings)

                if html is None:
                    warnings.append(f"无法获取列表页 (URL: {page_url})")
                    break

                page_items, has_more = self._parse_list_page(html, final_url)
                items.extend(page_items)
                pages_fetched += 1

                if not has_more:
                    break

                if len(items) >= limit:
                    items = items[:limit]
                    break

                current_page += 1

        if date_from or date_to:
            items = self._filter_by_date(items, date_from, date_to)

        next_cursor = None
        if pages_fetched >= max_pages or len(items) >= limit:
            next_cursor = {"page": page + pages_fetched, "list_type": list_type}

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
        """抓取发改委政策详情页. """
        warnings: list[str] = []
        detail_url = discovered_item.detail_url

        html, final_url, fetch_warnings = await self._fetch_url(detail_url)
        warnings.extend(fetch_warnings)

        if html is None:
            return FetchedPolicyDocument(
                source_external_id=self.build_external_id(discovered_item),
                title=discovered_item.title,
                detail_url=detail_url,
                warnings=warnings,
            )

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        title = self._extract_detail_title(soup) or discovered_item.title
        text_content = self._extract_detail_content(soup)
        html_content = self._extract_detail_html(soup)
        issuer = self._extract_issuer(soup)
        doc_number = self._extract_document_number(soup)
        publish_date = self._extract_publish_date(soup)
        effective_date = self._extract_effective_date(soup)
        attachments = self._extract_attachments(soup, final_url)
        canonical_url = self._extract_canonical_url(soup) or final_url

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
        """测试与发改委官网的连接. """
        start = time.monotonic()
        html, _, warnings = await self._fetch_url(_NDRC_BASE)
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
                message="无法连接到发改委官网",
                warnings=warnings,
            )

    # ── List page helpers ──────────────────────────────────────────────────

    @staticmethod
    def _get_list_urls(list_type: str) -> list[str]:
        """获取列表页URL列表. """
        if list_type == "fagui":
            return [_NDRC_FAGUI_LIST]
        return [_NDRC_POLICY_LIST]

    @staticmethod
    def _build_page_url(base_list_url: str, page: int) -> str:
        """构建分页URL. """
        if page <= 1:
            return base_list_url
        base = base_list_url.rstrip("/")
        return f"{base}/index_{page}.html"

    def _parse_list_page(
        self, html: str, base_url: str
    ) -> tuple[list[DiscoveredPolicyItem], bool]:
        """解析列表页. """
        items: list[DiscoveredPolicyItem] = []
        has_more = False

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        # NDRC list page patterns
        list_items = soup.select(
            ".news-list li, .list-content li, .file-list li, "
            "ul.list li, .content-list li, .xxgk_list li, "
            "table.list_table tr"
        )

        if not list_items:
            list_items = soup.select("li")

        for li in list_items:
            try:
                item = self._parse_list_item(li, base_url)
                if item is not None:
                    items.append(item)
            except Exception as exc:
                logger.debug("解析列表项失败: %s", exc)
                continue

        next_links = soup.select(
            "a.next, .pagination a.next, a:contains('下一页')"
        )
        if next_links:
            has_more = True
        elif items:
            has_more = True

        return items, has_more

    def _parse_list_item(
        self, li: Tag, base_url: str
    ) -> DiscoveredPolicyItem | None:
        """解析单个列表项. """
        link_tag = li.find("a", href=True)
        if not link_tag:
            return None

        href = link_tag.get("href", "")
        if not href:
            return None

        detail_url = self._make_absolute_url(base_url, href)
        title = link_tag.get_text(strip=True)
        if not title:
            return None

        if any(skip in title for skip in ["更多", "下一页", "上一页", "返回"]):
            return None

        publish_date: date | None = None
        date_tag = li.find("span", class_=re.compile(r"date|time", re.I))
        if date_tag:
            publish_date = self._parse_chinese_date(date_tag.get_text(strip=True))
        if publish_date is None:
            date_match = re.search(
                r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)", li.get_text()
            )
            if date_match:
                publish_date = self._parse_chinese_date(date_match.group(1))

        external_id = f"{self.adapter_name}:{detail_url}"

        return DiscoveredPolicyItem(
            source_external_id=external_id,
            title=title,
            detail_url=detail_url,
            publish_date=publish_date,
            issuer_text="国家发展改革委",
            document_type_hint="industry_policy",
            metadata={"list_page_source": base_url},
        )

    # ── Detail page helpers ────────────────────────────────────────────────

    @staticmethod
    def _extract_detail_title(soup: BeautifulSoup) -> str | None:
        """提取详情页标题. """
        for selector in [
            "h1.article-title",
            "h1.title",
            ".detail-title h1",
            ".content-title",
            "h1",
            "#articleTitle",
        ]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    return text
        return None

    @staticmethod
    def _extract_detail_content(soup: BeautifulSoup) -> str | None:
        """提取详情页正文. """
        for tag_name in ("script", "style", "nav", "footer", "aside"):
            for tag in soup.find_all(tag_name):
                tag.decompose()

        for selector in [
            "#zoom",
            ".article-content",
            ".detail-content",
            ".content",
            "article",
            ".main-content",
        ]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(separator="\n", strip=True)
                if text and len(text) > 50:
                    return text

        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
            if text and len(text) > 50:
                return text
        return None

    @staticmethod
    def _extract_detail_html(soup: BeautifulSoup) -> str | None:
        """提取详情页正文HTML. """
        for selector in [
            "#zoom",
            ".article-content",
            ".detail-content",
            ".content",
            "article",
        ]:
            tag = soup.select_one(selector)
            if tag:
                return str(tag)
        return None

    @staticmethod
    def _extract_issuer(soup: BeautifulSoup) -> str | None:
        """提取发文机关. """
        meta = soup.find("meta", attrs={"name": "source"})
        if meta and meta.get("content"):
            return meta["content"].strip()  # type: ignore[return-value]

        for text_pattern in ["来源：", "发文机关：", "发布机构："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    issuer = full_text.replace(text_pattern, "").strip()
                    if issuer:
                        return issuer
        return None

    @staticmethod
    def _extract_document_number(soup: BeautifulSoup) -> str | None:
        """提取发文字号. """
        for text_pattern in ["发文字号：", "文号："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    doc_num = full_text.replace(text_pattern, "").strip()
                    if doc_num:
                        return doc_num

        # NDRC specific: 发改〔2024〕1号
        text = soup.get_text()
        m = re.search(r"发改〔\d{4}〕\d+号?", text)
        if m:
            return m.group(0)

        return None

    @staticmethod
    def _extract_publish_date(soup: BeautifulSoup) -> date | None:
        """提取发布日期. """
        meta = soup.find("meta", attrs={"name": "publishdate"})
        if meta and meta.get("content"):
            parsed = BasePolicySourceAdapter._parse_chinese_date(
                meta["content"].strip()  # type: ignore[arg-type]
            )
            if parsed:
                return parsed

        for text_pattern in ["发布日期：", "发布时间："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    date_str = full_text.replace(text_pattern, "").strip()
                    parsed = BasePolicySourceAdapter._parse_chinese_date(date_str)
                    if parsed:
                        return parsed
        return None

    @staticmethod
    def _extract_effective_date(soup: BeautifulSoup) -> date | None:
        """提取施行日期. """
        for text_pattern in ["施行日期：", "生效日期：", "实施日期："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    date_str = full_text.replace(text_pattern, "").strip()
                    parsed = BasePolicySourceAdapter._parse_chinese_date(date_str)
                    if parsed:
                        return parsed
        return None

    @staticmethod
    def _extract_attachments(
        soup: BeautifulSoup, base_url: str
    ) -> list[PolicyAttachmentCandidate]:
        """提取附件. """
        attachments: list[PolicyAttachmentCandidate] = []

        attachment_sections = soup.select(
            ".attachment, .fujian, #attachment, .accessory, .download"
        )

        for section in attachment_sections:
            links = section.find_all("a", href=True)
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
    def _extract_canonical_url(soup: BeautifulSoup) -> str | None:
        """提取规范URL. """
        canonical = soup.find("link", rel="canonical")
        if canonical and canonical.get("href"):
            return canonical["href"]  # type: ignore[return-value]
        return None

    # ── Helpers ────────────────────────────────────────────────────────────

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
