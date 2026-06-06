"""ManualPolicyImportAdapter – 手动URL/文件导入适配器."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from bs4 import BeautifulSoup

from .base import (
    BasePolicySourceAdapter,
    DiscoveredPolicyItem,
    FetchedPolicyDocument,
    PolicyAdapterTestResult,
    PolicyAttachmentCandidate,
    PolicyDiscoveryResult,
)

logger = logging.getLogger(__name__)


class ManualPolicyImportAdapter(BasePolicySourceAdapter):
    """手动URL/文件导入适配器.

    用于用户手动输入URL导入政策文件的场景。
    - discover: 返回空结果（手动导入没有发现阶段）
    - fetch_detail: 抓取指定URL并返回 FetchedPolicyDocument
    - test_connection: 始终返回成功（无需测试源连接）
    """

    adapter_name: str = "manual"
    adapter_version: str = "0.1.0"
    display_name: str = "手动导入"
    description: str = "手动URL导入政策文件，无自动发现功能"
    supports_incremental_sync: bool = False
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
        """手动导入没有发现阶段，始终返回空结果. """
        return PolicyDiscoveryResult(
            items=[],
            next_cursor=None,
            has_more=False,
            warnings=["手动导入适配器不支持自动发现"],
        )

    # ── Fetch detail ───────────────────────────────────────────────────────

    async def fetch_detail(
        self,
        discovered_item: DiscoveredPolicyItem,
    ) -> FetchedPolicyDocument:
        """抓取指定URL的政策详情. """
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

        # Extract basic metadata
        title = self._extract_title(soup) or discovered_item.title
        text_content = self._extract_content(soup)
        html_content = self._extract_html_content(soup)
        issuer = self._extract_issuer(soup)
        doc_number = self._extract_document_number(soup)
        publish_date = self._extract_publish_date(soup)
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
            document_number_text=doc_number or discovered_item.document_number_text,
            publish_date=publish_date or discovered_item.publish_date,
            attachments=attachments,
            metadata={
                "adapter": self.adapter_name,
                "adapter_version": self.adapter_version,
                "fetch_url": final_url,
                "import_method": "manual",
            },
            warnings=warnings,
        )

    # ── Test connection ────────────────────────────────────────────────────

    async def test_connection(self) -> PolicyAdapterTestResult:
        """手动导入无需测试源连接，始终返回成功. """
        return PolicyAdapterTestResult(
            adapter_name=self.adapter_name,
            status="success",
            latency_ms=0,
            message="手动导入适配器始终可用",
        )

    # ── Convenience method ─────────────────────────────────────────────────

    async def import_url(
        self,
        url: str,
        title: str | None = None,
        issuer_text: str | None = None,
    ) -> FetchedPolicyDocument:
        """便捷方法：直接从URL导入政策文件.

        Args:
            url: 要导入的政策页面URL
            title: 可选的标题覆盖
            issuer_text: 可选的发文机关覆盖

        Returns:
            FetchedPolicyDocument 包含抓取的内容
        """
        item = DiscoveredPolicyItem(
            source_external_id=f"manual:{url}",
            title=title or url,
            detail_url=url,
            issuer_text=issuer_text,
        )
        return await self.fetch_detail(item)

    # ── HTML parsing helpers ───────────────────────────────────────────────

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str | None:
        """提取标题. """
        for selector in ["h1", "h1.title", ".article-title", "#articleTitle", "title"]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    return text
        return None

    @staticmethod
    def _extract_content(soup: BeautifulSoup) -> str | None:
        """提取正文文本. """
        for tag_name in ("script", "style", "nav", "footer", "aside"):
            for tag in soup.find_all(tag_name):
                tag.decompose()

        for selector in [
            "#UCAP-CONTENT", "#zoom",
            ".article-content", ".detail-content", ".content",
            "article", "main",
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
    def _extract_html_content(soup: BeautifulSoup) -> str | None:
        """提取正文HTML. """
        for selector in [
            "#UCAP-CONTENT", "#zoom",
            ".article-content", ".detail-content", ".content",
            "article",
        ]:
            tag = soup.select_one(selector)
            if tag:
                return str(tag)
        return None

    @staticmethod
    def _extract_issuer(soup: BeautifulSoup) -> str | None:
        """提取发文机关. """
        import re as _re

        meta = soup.find("meta", attrs={"name": "source"})
        if meta and meta.get("content"):
            return meta["content"].strip()  # type: ignore[return-value]

        for text_pattern in ["来源：", "发文机关：", "发布机构："]:
            tag = soup.find(string=_re.compile(_re.escape(text_pattern)))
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
        import re as _re

        for text_pattern in ["发文字号：", "文号："]:
            tag = soup.find(string=_re.compile(_re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    doc_num = full_text.replace(text_pattern, "").strip()
                    if doc_num:
                        return doc_num

        text = soup.get_text()
        m = _re.search(r"[\u4e00-\u9fff]〔\d{4}〕\d+号?", text)
        if m:
            return m.group(0)
        return None

    @staticmethod
    def _extract_publish_date(soup: BeautifulSoup) -> date | None:
        """提取发布日期. """
        import re as _re

        meta = soup.find("meta", attrs={"name": "publishdate"})
        if meta and meta.get("content"):
            parsed = BasePolicySourceAdapter._parse_chinese_date(
                meta["content"].strip()  # type: ignore[arg-type]
            )
            if parsed:
                return parsed

        for text_pattern in ["发布日期：", "发布时间："]:
            tag = soup.find(string=_re.compile(_re.escape(text_pattern)))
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

        for section in soup.select(".attachment, .fujian, #attachment, .download"):
            for link in section.find_all("a", href=True):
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
