from __future__ import annotations

import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag

from .base import BaseDocumentParser, ParsedDocument, ParsedSection, ParsedTable

_CHINESE_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
_REMOVE_TAGS = {"script", "style", "nav", "footer", "header", "aside", "noscript"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
_CONTENT_TAGS = ["main", "article", "body"]


class HTMLParser(BaseDocumentParser):
    parser_name: str = "html"
    parser_version: str = "1.0.0"
    supported_mime_types: list[str] = [
        "text/html",
        "application/xhtml+xml",
    ]
    supported_extensions: list[str] = [".html", ".htm", ".xhtml"]

    def parse(self, file_path: Path, metadata: dict | None = None) -> ParsedDocument:
        metadata = metadata or {}
        warnings: list[str] = []

        try:
            raw = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                raw = file_path.read_text(encoding="latin-1")
                warnings.append("文件非UTF-8编码，已使用latin-1回退读取")
            except Exception as exc:
                return ParsedDocument(
                    warnings=[f"无法读取HTML文件: {exc}"],
                    metadata=metadata,
                )
        except Exception as exc:
            return ParsedDocument(
                warnings=[f"无法读取HTML文件: {exc}"],
                metadata=metadata,
            )

        try:
            soup = BeautifulSoup(raw, "lxml")

            # --- 移除无关标签 ---
            for tag in soup.find_all(_REMOVE_TAGS):
                tag.decompose()

            # --- 提取标题 ---
            title = self._extract_title(soup)

            # --- 提取源URL ---
            source_url = self._extract_source_url(soup)
            if source_url:
                metadata["source_url"] = source_url

            # --- 提取主内容区域 ---
            content_root = self._find_content_root(soup)

            # --- 解析章节和表格 ---
            sections, tables = self._parse_content(content_root)

            # --- 提取全文 ---
            full_text = self._get_text(content_root)

            # --- 语言检测 ---
            lang_attr = soup.find("html", attrs={"lang": True})
            if lang_attr:
                language = lang_attr["lang"]  # type: ignore[index]
            else:
                language = self._detect_language(full_text)

            # --- 统计 ---
            metadata.update(
                {
                    "word_count": self._count_words(full_text),
                    "char_count": len(full_text),
                }
            )

            return ParsedDocument(
                title=title,
                language=language,
                text=full_text,
                sections=sections,
                pages=[],
                tables=tables,
                metadata=metadata,
                warnings=warnings,
            )
        except Exception as exc:
            warnings.append(f"HTML解析过程中出错: {exc}")
            return ParsedDocument(
                text=raw,
                metadata=metadata,
                warnings=warnings,
            )

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str | None:
        """从<title>或<h1>提取标题。"""
        title_tag = soup.find("title")
        if title_tag and title_tag.string and title_tag.string.strip():
            return title_tag.string.strip()

        h1_tag = soup.find("h1")
        if h1_tag:
            text = h1_tag.get_text(strip=True)
            if text:
                return text

        return None

    @staticmethod
    def _extract_source_url(soup: BeautifulSoup) -> str | None:
        """从canonical链接或meta标签提取源URL。"""
        canonical = soup.find("link", rel="canonical")
        if canonical and canonical.get("href"):
            return canonical["href"]  # type: ignore[return-value]

        og_url = soup.find("meta", attrs={"property": "og:url"})
        if og_url and og_url.get("content"):
            return og_url["content"]  # type: ignore[return-value]

        return None

    @staticmethod
    def _find_content_root(soup: BeautifulSoup) -> Tag:
        """按优先级查找主内容区域：<main> > <article> > <body>。"""
        for tag_name in _CONTENT_TAGS:
            found = soup.find(tag_name)
            if found:
                return found  # type: ignore[return-value]
        return soup.body if soup.body else soup  # type: ignore[return-value]

    @staticmethod
    def _parse_content(
        root: Tag,
    ) -> tuple[list[ParsedSection], list[ParsedTable]]:
        """从HTML内容中提取章节和表格。"""
        sections: list[ParsedSection] = []
        tables: list[ParsedTable] = []
        order_index = 0

        current_title: str | None = None
        current_level = 0
        current_parts: list[str] = []

        def flush() -> None:
            nonlocal order_index
            text_content = "\n".join(current_parts).strip()
            if current_title is not None or text_content:
                sections.append(
                    ParsedSection(
                        title=current_title,
                        section_type="heading",
                        level=current_level,
                        order_index=order_index,
                        text_content=text_content,
                    )
                )
                order_index += 1

        for child in root.children:
            if not isinstance(child, Tag):
                text = str(child).strip()
                if text:
                    current_parts.append(text)
                continue

            tag_name = child.name.lower() if child.name else ""

            # --- 标题 ---
            if tag_name in _HEADING_TAGS:
                flush()
                heading_text = child.get_text(strip=True)
                current_title = heading_text if heading_text else None
                current_level = int(tag_name[1])
                current_parts = []
                continue

            # --- 表格 ---
            if tag_name == "table":
                parsed_table = HTMLParser._parse_html_table(child)
                if parsed_table is not None:
                    tables.append(parsed_table)
                continue

            # --- 其他元素 ---
            text = child.get_text(separator=" ", strip=True)
            if text:
                current_parts.append(text)

        flush()
        return sections, tables

    @staticmethod
    def _parse_html_table(table_tag: Tag) -> ParsedTable | None:
        """将HTML <table>转换为ParsedTable。"""
        # 提取caption
        caption_tag = table_tag.find("caption")
        caption = caption_tag.get_text(strip=True) if caption_tag else None

        headers: list[str] = []
        rows: list[list[str]] = []

        # 提取表头
        thead = table_tag.find("thead")
        if thead:
            for th_row in thead.find_all("tr"):
                for th in th_row.find_all(["th", "td"]):
                    headers.append(th.get_text(strip=True))

        # 如果没有thead，尝试从第一行的th获取
        if not headers:
            first_row = table_tag.find("tr")
            if first_row:
                th_cells = first_row.find_all("th")
                if th_cells:
                    headers = [th.get_text(strip=True) for th in th_cells]

        # 提取表体
        tbody = table_tag.find("tbody")
        row_container = tbody if tbody else table_tag

        for tr in row_container.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if not cells:
                continue
            row_data = [cell.get_text(strip=True) for cell in cells]
            # 跳过纯表头行（如果已经从thead提取了headers）
            if thead and all(cell.name == "th" for cell in cells):
                continue
            rows.append(row_data)

        # 如果没有thead且第一行看起来是表头，将其作为headers
        if not headers and rows:
            # 检查第一行是否在thead中
            first_tr = table_tag.find("tr")
            if first_tr:
                first_cells = first_tr.find_all(["th", "td"])
                if all(c.name == "th" for c in first_cells):
                    headers = rows.pop(0)

        # 生成文本表示
        text_parts: list[str] = []
        if headers:
            text_parts.append(" | ".join(headers))
            text_parts.append("-" * max(len(h) for h in headers) * 2 if headers else 10)
        for row in rows:
            text_parts.append(" | ".join(row))
        text_representation = "\n".join(text_parts)

        if not headers and not rows:
            return None

        return ParsedTable(
            caption=caption,
            headers=headers,
            rows=rows,
            text_representation=text_representation,
        )

    @staticmethod
    def _get_text(tag: Tag) -> str:
        """提取标签内的纯文本，保持适当间距。"""
        return tag.get_text(separator="\n", strip=True)

    @staticmethod
    def _detect_language(text: str) -> str:
        """简单语言检测。"""
        chinese_count = len(_CHINESE_CHAR_RE.findall(text))
        if chinese_count > len(text) * 0.05:
            return "zh"
        return "en"

    @staticmethod
    def _count_words(text: str) -> int:
        """统计词数。"""
        chinese_chars = len(_CHINESE_CHAR_RE.findall(text))
        non_chinese = _CHINESE_CHAR_RE.sub(" ", text)
        english_words = len(non_chinese.split())
        return chinese_chars + english_words
