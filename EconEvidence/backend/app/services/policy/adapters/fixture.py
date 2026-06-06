"""FixturePolicyAdapter – 离线测试适配器，从本地文件加载政策数据."""

from __future__ import annotations

import logging
import re
import time
from datetime import date
from pathlib import Path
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

_DEFAULT_FIXTURE_DIR = "data/samples/policy_sources"


class FixturePolicyAdapter(BasePolicySourceAdapter):
    """离线测试适配器，从本地 fixture 文件加载政策数据.

    用于测试和演示，不发送任何网络请求。
    支持从指定目录加载 HTML 文件作为政策源数据。

    目录结构约定::

        fixture_dir/
        ├── list/
        │   ├── page_1.html      # 列表页
        │   └── page_2.html      # 列表页（可选）
        └── detail/
            ├── item_001.html     # 详情页
            └── item_002.html     # 详情页

    也可以使用 JSON 索引文件来定义条目::

        fixture_dir/
        ├── index.json            # 条目索引
        └── detail/
            ├── item_001.html
            └── item_002.html

    index.json 格式::

        [
            {
                "source_external_id": "fixture:item_001",
                "title": "示例政策文件",
                "detail_url": "fixture://item_001",
                "publish_date": "2024-01-15",
                "issuer_text": "示例机关",
                "document_number_text": "示例〔2024〕1号"
            }
        ]
    """

    adapter_name: str = "fixture"
    adapter_version: str = "0.1.0"
    display_name: str = "测试夹具适配器"
    description: str = "从本地 fixture 文件加载政策数据，用于测试和演示"
    supports_incremental_sync: bool = False
    supports_attachments: bool = True
    enabled: bool = True

    def __init__(self, fixture_dir: str | None = None) -> None:
        super().__init__()
        self._fixture_dir = Path(fixture_dir or _DEFAULT_FIXTURE_DIR)
        self._cached_items: list[DiscoveredPolicyItem] | None = None

    @property
    def fixture_dir(self) -> Path:
        """Return the fixture directory path."""
        return self._fixture_dir

    @fixture_dir.setter
    def fixture_dir(self, value: str | Path) -> None:
        """Set the fixture directory path and clear cache."""
        self._fixture_dir = Path(value)
        self._cached_items = None

    # ── Discover ───────────────────────────────────────────────────────────

    async def discover(
        self,
        date_from: date | None = None,
        date_to: date | None = None,
        cursor: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> PolicyDiscoveryResult:
        """从 fixture 文件发现政策条目. """
        warnings: list[str] = []

        items = self._load_items()
        if items is None:
            warnings.append(f"无法加载 fixture 数据 (目录: {self._fixture_dir})")
            return PolicyDiscoveryResult(items=[], warnings=warnings)

        # Apply date filters
        if date_from or date_to:
            items = self._filter_by_date(items, date_from, date_to)

        # Apply limit
        items = items[:limit]

        return PolicyDiscoveryResult(
            items=items,
            next_cursor=None,
            has_more=False,
            warnings=warnings,
        )

    # ── Fetch detail ───────────────────────────────────────────────────────

    async def fetch_detail(
        self,
        discovered_item: DiscoveredPolicyItem,
    ) -> FetchedPolicyDocument:
        """从 fixture 文件加载政策详情. """
        warnings: list[str] = []

        # Extract item ID from detail_url (format: fixture://item_id)
        item_id = self._extract_item_id(discovered_item.detail_url)

        # Try loading HTML detail file
        html_content = self._load_detail_html(item_id)

        if html_content is None:
            # Return basic info from discovered item
            return FetchedPolicyDocument(
                source_external_id=self.build_external_id(discovered_item),
                title=discovered_item.title,
                detail_url=discovered_item.detail_url,
                text_content=f"[Fixture] {discovered_item.title}",
                issuer_text=discovered_item.issuer_text,
                document_number_text=discovered_item.document_number_text,
                publish_date=discovered_item.publish_date,
                metadata={
                    "adapter": self.adapter_name,
                    "adapter_version": self.adapter_version,
                    "item_id": item_id,
                },
                warnings=warnings,
            )

        # Parse HTML
        try:
            soup = BeautifulSoup(html_content, "lxml")
        except Exception:
            soup = BeautifulSoup(html_content, "html.parser")

        # Extract content
        title = self._extract_title(soup) or discovered_item.title
        text_content = self._extract_content(soup)
        issuer = self._extract_issuer(soup)
        doc_number = self._extract_document_number(soup)
        publish_date = self._extract_publish_date(soup)
        attachments = self._extract_attachments(soup)

        return FetchedPolicyDocument(
            source_external_id=self.build_external_id(discovered_item),
            title=title,
            detail_url=discovered_item.detail_url,
            html_content=html_content,
            text_content=text_content,
            issuer_text=issuer or discovered_item.issuer_text,
            document_number_text=doc_number or discovered_item.document_number_text,
            publish_date=publish_date or discovered_item.publish_date,
            attachments=attachments,
            metadata={
                "adapter": self.adapter_name,
                "adapter_version": self.adapter_version,
                "item_id": item_id,
                "source": "fixture",
            },
            warnings=warnings,
        )

    # ── Test connection ────────────────────────────────────────────────────

    async def test_connection(self) -> PolicyAdapterTestResult:
        """测试 fixture 目录是否可用. """
        start = time.monotonic()

        if self._fixture_dir.exists() and self._fixture_dir.is_dir():
            items = self._load_items()
            elapsed_ms = int((time.monotonic() - start) * 1000)
            if items is not None:
                return PolicyAdapterTestResult(
                    adapter_name=self.adapter_name,
                    status="success",
                    latency_ms=elapsed_ms,
                    discovered_count=len(items),
                    message=f"Fixture目录可用，包含 {len(items)} 个条目",
                )
            else:
                return PolicyAdapterTestResult(
                    adapter_name=self.adapter_name,
                    status="success",
                    latency_ms=elapsed_ms,
                    message="Fixture目录存在但无数据",
                    warnings=["目录中未找到有效的 fixture 数据"],
                )
        else:
            elapsed_ms = int((time.monotonic() - start) * 1000)
            return PolicyAdapterTestResult(
                adapter_name=self.adapter_name,
                status="failed",
                latency_ms=elapsed_ms,
                message=f"Fixture目录不存在: {self._fixture_dir}",
            )

    # ── Item loading ───────────────────────────────────────────────────────

    def _load_items(self) -> list[DiscoveredPolicyItem] | None:
        """从 fixture 目录加载政策条目.

        优先尝试 index.json，然后尝试解析列表页 HTML。
        """
        if self._cached_items is not None:
            return self._cached_items

        items: list[DiscoveredPolicyItem] = []

        # Try loading from index.json
        index_path = self._fixture_dir / "index.json"
        if index_path.exists():
            items = self._load_from_index(index_path)
            if items:
                self._cached_items = items
                return items

        # Try loading from list page HTML files
        list_dir = self._fixture_dir / "list"
        if list_dir.exists() and list_dir.is_dir():
            items = self._load_from_list_pages(list_dir)
            if items:
                self._cached_items = items
                return items

        # Try loading from detail directory (create items from filenames)
        detail_dir = self._fixture_dir / "detail"
        if detail_dir.exists() and detail_dir.is_dir():
            items = self._load_from_detail_dir(detail_dir)
            if items:
                self._cached_items = items
                return items

        # Try the fixture dir itself for HTML files
        if self._fixture_dir.exists():
            items = self._load_from_detail_dir(self._fixture_dir)
            if items:
                self._cached_items = items
                return items

        return None

    @staticmethod
    def _load_from_index(index_path: Path) -> list[DiscoveredPolicyItem]:
        """从 index.json 加载条目. """
        import json

        try:
            data = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("无法读取 index.json: %s", exc)
            return []

        if not isinstance(data, list):
            return []

        items: list[DiscoveredPolicyItem] = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            try:
                publish_date = None
                if "publish_date" in entry and entry["publish_date"]:
                    publish_date = BasePolicySourceAdapter._parse_chinese_date(
                        str(entry["publish_date"])
                    )

                items.append(
                    DiscoveredPolicyItem(
                        source_external_id=entry.get(
                            "source_external_id",
                            f"fixture:{entry.get('detail_url', '')}",
                        ),
                        title=entry.get("title", "未命名"),
                        detail_url=entry.get("detail_url", ""),
                        publish_date=publish_date,
                        issuer_text=entry.get("issuer_text"),
                        document_number_text=entry.get("document_number_text"),
                        document_type_hint=entry.get("document_type_hint"),
                        metadata=entry.get("metadata", {}),
                    )
                )
            except Exception as exc:
                logger.debug("解析 index.json 条目失败: %s", exc)
                continue

        return items

    def _load_from_list_pages(self, list_dir: Path) -> list[DiscoveredPolicyItem]:
        """从列表页 HTML 文件加载条目. """
        items: list[DiscoveredPolicyItem] = []

        for html_file in sorted(list_dir.glob("*.html")):
            try:
                html = html_file.read_text(encoding="utf-8")
            except Exception as exc:
                logger.warning("无法读取 %s: %s", html_file, exc)
                continue

            try:
                soup = BeautifulSoup(html, "lxml")
            except Exception:
                soup = BeautifulSoup(html, "html.parser")

            # Parse list items using common selectors
            for li in soup.select("li, .item, .news_item, tr"):
                link = li.find("a", href=True)
                if not link:
                    continue

                title = link.get_text(strip=True)
                if not title:
                    continue

                href = link.get("href", "")
                detail_url = f"fixture://{href}" if not href.startswith("http") else href

                # Try to extract date
                publish_date: date | None = None
                date_match = re.search(
                    r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)", li.get_text()
                )
                if date_match:
                    publish_date = self._parse_chinese_date(date_match.group(1))

                external_id = f"fixture:{html_file.stem}:{title[:20]}"

                items.append(
                    DiscoveredPolicyItem(
                        source_external_id=external_id,
                        title=title,
                        detail_url=detail_url,
                        publish_date=publish_date,
                        metadata={"source_file": str(html_file)},
                    )
                )

        return items

    @staticmethod
    def _load_from_detail_dir(detail_dir: Path) -> list[DiscoveredPolicyItem]:
        """从详情页目录创建条目（基于文件名）. """
        items: list[DiscoveredPolicyItem] = []

        for html_file in sorted(detail_dir.glob("*.html")):
            item_id = html_file.stem
            # Use filename as title hint
            title = item_id.replace("_", " ").replace("-", " ")
            # Try to read title from file
            try:
                content = html_file.read_text(encoding="utf-8")
                soup = BeautifulSoup(content, "lxml")
                h1 = soup.find("h1")
                if h1:
                    title = h1.get_text(strip=True)
                elif soup.find("title"):
                    title_tag = soup.find("title")
                    if title_tag:
                        title = title_tag.get_text(strip=True)
            except Exception:
                pass

            items.append(
                DiscoveredPolicyItem(
                    source_external_id=f"fixture:{item_id}",
                    title=title,
                    detail_url=f"fixture://{item_id}",
                    metadata={"source_file": str(html_file)},
                )
            )

        return items

    # ── Detail loading ─────────────────────────────────────────────────────

    def _load_detail_html(self, item_id: str) -> str | None:
        """加载详情页 HTML. """
        # Try detail/ directory first
        detail_path = self._fixture_dir / "detail" / f"{item_id}.html"
        if detail_path.exists():
            try:
                return detail_path.read_text(encoding="utf-8")
            except Exception as exc:
                logger.warning("无法读取详情文件 %s: %s", detail_path, exc)
                return None

        # Try fixture root
        root_path = self._fixture_dir / f"{item_id}.html"
        if root_path.exists():
            try:
                return root_path.read_text(encoding="utf-8")
            except Exception as exc:
                logger.warning("无法读取详情文件 %s: %s", root_path, exc)
                return None

        return None

    @staticmethod
    def _extract_item_id(detail_url: str) -> str:
        """从 detail_url 提取 item ID. """
        if detail_url.startswith("fixture://"):
            return detail_url[len("fixture://"):]
        # Fallback: use the URL as-is
        return detail_url.rsplit("/", 1)[-1].replace(".html", "")

    # ── HTML parsing helpers ───────────────────────────────────────────────

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str | None:
        """从 fixture HTML 提取标题. """
        for selector in ["h1", ".title", "#title", "title"]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    return text
        return None

    @staticmethod
    def _extract_content(soup: BeautifulSoup) -> str | None:
        """从 fixture HTML 提取正文. """
        for tag_name in ("script", "style"):
            for tag in soup.find_all(tag_name):
                tag.decompose()

        for selector in [
            ".content", ".article-content", "#content",
            "article", "main", "body",
        ]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(separator="\n", strip=True)
                if text and len(text) > 20:
                    return text
        return None

    @staticmethod
    def _extract_issuer(soup: BeautifulSoup) -> str | None:
        """从 fixture HTML 提取发文机关. """
        for selector in [".issuer", ".source", ".org"]:
            tag = soup.select_one(selector)
            if tag:
                text = tag.get_text(strip=True)
                if text:
                    return text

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
        """从 fixture HTML 提取发文字号. """
        for text_pattern in ["发文字号：", "文号："]:
            tag = soup.find(string=re.compile(re.escape(text_pattern)))
            if tag:
                parent = tag.parent
                if parent:
                    full_text = parent.get_text(strip=True)
                    doc_num = full_text.replace(text_pattern, "").strip()
                    if doc_num:
                        return doc_num

        text = soup.get_text()
        m = re.search(r"[\u4e00-\u9fff]〔\d{4}〕\d+号?", text)
        if m:
            return m.group(0)
        return None

    @staticmethod
    def _extract_publish_date(soup: BeautifulSoup) -> date | None:
        """从 fixture HTML 提取发布日期. """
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
    def _extract_attachments(soup: BeautifulSoup) -> list[PolicyAttachmentCandidate]:
        """从 fixture HTML 提取附件. """
        attachments: list[PolicyAttachmentCandidate] = []

        for section in soup.select(".attachment, .fujian, #attachment"):
            for link in section.find_all("a", href=True):
                href = link.get("href", "")
                if not href or href.startswith(("javascript:", "#", "mailto:")):
                    continue

                file_name = link.get_text(strip=True) or None
                attachments.append(
                    PolicyAttachmentCandidate(
                        url=href,
                        file_name=file_name,
                        attachment_type="attachment",
                    )
                )

        return attachments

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
