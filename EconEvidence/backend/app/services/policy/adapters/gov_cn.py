"""GovCNPolicyAdapter – 中国政府网 (www.gov.cn) 政策源适配器."""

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

_GOV_CN_BASE = "https://www.gov.cn"
_GOV_CN_POLICY_LIST = "https://www.gov.cn/zhengce/zuixin/"
_GOV_CN_DETAIL_PREFIX = "https://www.gov.cn/zhengce/content/"


class GovCNPolicyAdapter(BasePolicySourceAdapter):
    """中国政府网 (www.gov.cn) 政策源适配器.

    从国务院政策发布页面发现和抓取政策文件。
    支持分页浏览和增量同步。
    """

    adapter_name: str = "gov_cn"
    adapter_version: str = "0.1.0"
    display_name: str = "中国政府网"
    description: str = "从 www.gov.cn 抓取国务院发布的政策文件"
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
        """从中国政府网政策列表页发现政策条目.

        分页通过 cursor 中的 page 字段实现。
        """
        warnings: list[str] = []
        items: list[DiscoveredPolicyItem] = []

        page = 1
        if cursor and "page" in cursor:
            page = cursor["page"]

        max_pages = self._settings.POLICY_MAX_DISCOVERY_PAGES
        pages_fetched = 0

        while pages_fetched < max_pages and len(items) < limit:
            list_url = self._build_list_url(page)
            html, final_url, fetch_warnings = await self._fetch_url(list_url)
            warnings.extend(fetch_warnings)

            if html is None:
                warnings.append(f"无法获取列表页 (页码: {page})")
                break

            page_items, has_more = self._parse_list_page(html, final_url)
            items.extend(page_items)
            pages_fetched += 1

            if not has_more:
                break

            if len(items) >= limit:
                items = items[:limit]
                break

            page += 1

        # Apply date filters
        if date_from or date_to:
            items = self._filter_by_date(items, date_from, date_to)

        next_cursor = None
        if pages_fetched >= max_pages or len(items) >= limit:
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
        """抓取政策详情页的完整内容. """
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
            # Fallback to html.parser
            soup = BeautifulSoup(html, "html.parser")

        # Extract title
        title = self._extract_detail_title(soup) or discovered_item.title

        # Extract content
        text_content = self._extract_detail_content(soup)
        html_content = self._extract_detail_html(soup)

        # Extract metadata
        issuer = self._extract_issuer(soup)
        doc_number = self._extract_document_number(soup)
        publish_date = self._extract_publish_date(soup)
        issue_date = self._extract_issue_date(soup)
        effective_date = self._extract_effective_date(soup)

        # Extract attachments
        attachments = self._extract_attachments(soup, final_url)

        # Canonical URL
        canonical_url = self._extract_canonical_url(soup) or final_url

        return FetchedPolicyDocument(
            source_external_id=self.build_external_id(discovered_item),
            title=title,
            detail_url=detail_url,
            canonical_url=canonical_url,
            html_content=html_content,
            text_content=text_content,
            issuer_text=issuer,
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
        """测试与中国政府网的连接. """
        start = time.monotonic()
        html, _, warnings = await self._fetch_url(_GOV_CN_POLICY_LIST)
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
                message="无法连接到中国政府网",
                warnings=warnings,
            )

    # ── List page parsing ──────────────────────────────────────────────────

    @staticmethod
    def _build_list_url(page: int) -> str:
        """构建列表页URL. """
        if page <= 1:
            return _GOV_CN_POLICY_LIST
        return f"{_GOV_CN_POLICY_LIST}index_{page}.html"

    def _parse_list_page(
        self, html: str, base_url: str
    ) -> tuple[list[DiscoveredPolicyItem], bool]:
        """解析列表页HTML，提取政策条目.

        Returns (items, has_more).
        """
        items: list[DiscoveredPolicyItem] = []
        has_more = False

        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")

        # Try common list page selectors for gov.cn
        # The site uses various layouts; try multiple selectors
        list_containers = soup.select(
            ".data_list, .list, .news_list, .content_list, ul.list_02, "
            ".main-content .list, .policy-list"
        )

        if not list_containers:
            # Fallback: look for any list of links with dates
            list_containers = soup.select("body")

        for container in list_containers:
            # Find list items - try multiple patterns
            list_items = container.select(
                "li, .item, .news_item, .data_item, tr"
            )

            for li in list_items:
                try:
                    item = self._parse_list_item(li, base_url)
                    if item is not None:
                        items.append(item)
                except Exception as exc:
                    logger.debug("解析列表项失败: %s", exc)
                    continue

        # Check for pagination / next page indicator
        next_links = soup.select(
            "a.next, .pagination a.next, .page_next, "
            "a:contains('下一页'), a[title='下一页']"
        )
        if next_links:
            has_more = True

        # Also check if we found items (if we did, there might be more)
        if items:
            has_more = True

        return items, has_more

    def _parse_list_item(
        self, li: Tag, base_url: str
    ) -> DiscoveredPolicyItem | None:
        """解析单个列表项. """
        # Find link
        link_tag = li.find("a", href=True)
        if not link_tag:
            return None

        href = link_tag.get("href", "")
        if not href:
            return None

        # Only include links to policy detail pages
        detail_url = self._make_absolute_url(base_url, href)

        # Extract title
        title = link_tag.get_text(strip=True)
        if not title:
            return None

        # Skip non-policy links (navigation, etc.)
        if any(skip in title for skip in ["更多", "下一页", "上一页", "返回"]):
            return None

        # Extract date
        publish_date: date | None = None
        date_tag = li.find("span", class_=re.compile(r"date|time", re.I))
        if date_tag:
            publish_date = self._parse_chinese_date(date_tag.get_text(strip=True))
        if publish_date is None:
            # Try finding date in the text
            date_match = re.search(
                r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)", li.get_text()
            )
            if date_match:
                publish_date = self._parse_chinese_date(date_match.group(1))

        # Extract issuer (if available in list)
        issuer_text: str | None = None
        issuer_tag = li.find("span", class_=re.compile(r"source|org|dept", re.I))
        if issuer_tag:
            issuer_text = issuer_tag.get_text(strip=True)

        external_id = f"{self.adapter_name}:{detail_url}"

        return DiscoveredPolicyItem(
            source_external_id=external_id,
            title=title,
            detail_url=detail_url,
            publish_date=publish_date,
            issuer_text=issuer_text,
            metadata={"list_page_source": base_url},
        )

    # ── Detail page parsing ────────────────────────────────────────────────

    @staticmethod
    def _extract_detail_title(soup: BeautifulSoup) -> str | None:
        """从详情页提取标题. """
        # Try article title first
        for selector in [
            "h1.article-title",
            "h1.title",
            ".pages-title h1",
            ".article-header h1",
            "h1",
            ".detail-title",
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
        """从详情页提取正文文本. """
        # Remove noise tags
        for tag_name in ("script", "style", "nav", "footer", "aside"):
            for tag in soup.find_all(tag_name):
                tag.decompose()

        # Try common content containers
        for selector in [
            "#UCAP-CONTENT",
            ".article-content",
            ".pages-content",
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

        # Fallback: body text
        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
            if text and len(text) > 50:
                return text

        return None

    @staticmethod
    def _extract_detail_html(soup: BeautifulSoup) -> str | None:
        """从详情页提取正文HTML. """
        for selector in [
            "#UCAP-CONTENT",
            ".article-content",
            ".pages-content",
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
        # Try meta tags
        meta = soup.find("meta", attrs={"name": "source"})
        if meta and meta.get("content"):
            return meta["content"].strip()  # type: ignore[return-value]

        # Try visible elements
        for selector in [
            ".source",
            ".issuer",
            ".article-source",
            "meta[name='author']",
        ]:
            tag = soup.select_one(selector)
            if tag:
                if tag.name == "meta":
                    content = tag.get("content", "")
                else:
                    content = tag.get_text(strip=True)
                if content:
                    return content

        # Try finding issuer in subtitle / meta area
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
        # Try meta
        meta = soup.find("meta", attrs={"name": "docnumber"})
        if meta and meta.get("content"):
            return meta["content"].strip()  # type: ignore[return-value]

        # Try visible elements
        for text_pattern in ["发文字号：", "文号："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    doc_num = full_text.replace(text_pattern, "").strip()
                    if doc_num:
                        return doc_num

        # Try common patterns like 国发〔2024〕1号
        text = soup.get_text()
        m = re.search(r"[\u4e00-\u9fff]〔\d{4}〕\d+号?", text)
        if m:
            return m.group(0)

        return None

    @staticmethod
    def _extract_publish_date(soup: BeautifulSoup) -> date | None:
        """提取发布日期. """
        # Try meta
        meta = soup.find("meta", attrs={"name": "publishdate"})
        if meta and meta.get("content"):
            parsed = BasePolicySourceAdapter._parse_chinese_date(
                meta["content"].strip()  # type: ignore[arg-type]
            )
            if parsed:
                return parsed

        meta = soup.find("meta", attrs={"property": "article:published_time"})
        if meta and meta.get("content"):
            parsed = BasePolicySourceAdapter._parse_chinese_date(
                meta["content"].strip()  # type: ignore[arg-type]
            )
            if parsed:
                return parsed

        # Try visible elements
        for text_pattern in ["发布日期：", "发布时间：", "成文日期："]:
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
    def _extract_issue_date(soup: BeautifulSoup) -> date | None:
        """提取成文日期. """
        for text_pattern in ["成文日期："]:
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
        """提取附件链接. """
        attachments: list[PolicyAttachmentCandidate] = []

        # Look for attachment sections
        attachment_sections = soup.select(
            ".attachment, .fujian, #attachment, .accessory"
        )

        for section in attachment_sections:
            links = section.find_all("a", href=True)
            for link in links:
                href = link.get("href", "")
                if not href:
                    continue

                # Skip javascript: and # links
                if href.startswith(("javascript:", "#", "mailto:")):
                    continue

                url = BasePolicySourceAdapter._make_absolute_url(base_url, href)
                file_name = link.get_text(strip=True) or None

                # Guess mime type from extension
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
                # Include items without dates if no filter is specified
                if date_from is None and date_to is None:
                    filtered.append(item)
                continue
            if date_from and item.publish_date < date_from:
                continue
            if date_to and item.publish_date > date_to:
                continue
            filtered.append(item)
        return filtered
