from __future__ import annotations

import re
from pathlib import Path

from .base import BaseDocumentParser, ParsedDocument, ParsedSection, ParsedTable

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")
_FRONTMATTER_RE = re.compile(r"^---\s*$")
_TABLE_ROW_RE = re.compile(r"^\|(.+)\|$")
_TABLE_SEPARATOR_RE = re.compile(r"^\|[\s\-:|]+\|$")
_CODE_BLOCK_RE = re.compile(r"^```")
_CHINESE_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")


class MarkdownParser(BaseDocumentParser):
    parser_name: str = "markdown"
    parser_version: str = "1.0.0"
    supported_mime_types: list[str] = [
        "text/markdown",
        "text/x-markdown",
    ]
    supported_extensions: list[str] = [".md", ".markdown", ".mkd"]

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
                    warnings=[f"无法读取Markdown文件: {exc}"],
                    metadata=metadata,
                )
        except Exception as exc:
            return ParsedDocument(
                warnings=[f"无法读取Markdown文件: {exc}"],
                metadata=metadata,
            )

        try:
            # --- 提取YAML front matter ---
            front_matter: dict = {}
            content = raw
            lines = raw.split("\n")

            if lines and _FRONTMATTER_RE.match(lines[0].strip()):
                end_index = None
                for i in range(1, len(lines)):
                    if _FRONTMATTER_RE.match(lines[i].strip()):
                        end_index = i
                        break
                if end_index is not None:
                    fm_text = "\n".join(lines[1:end_index])
                    front_matter = self._parse_front_matter(fm_text)
                    content = "\n".join(lines[end_index + 1 :])
                else:
                    warnings.append("检测到front matter起始标记但未找到结束标记")

            # --- 提取标题 ---
            title = front_matter.get("title")
            if not title:
                for line in content.split("\n"):
                    m = _HEADING_RE.match(line)
                    if m and len(m.group(1)) == 1:
                        title = m.group(2).strip()
                        break

            # --- 解析章节和表格 ---
            sections, tables = self._parse_content(content)

            # --- 语言检测 ---
            language = self._detect_language(content)

            # --- 统计 ---
            metadata.update(
                {
                    "char_count": len(content),
                    "word_count": self._count_words(content),
                    "has_front_matter": bool(front_matter),
                    **{
                        f"front_matter_{k}": v
                        for k, v in front_matter.items()
                        if isinstance(v, (str, int, float, bool))
                    },
                }
            )

            return ParsedDocument(
                title=title,
                language=language,
                text=content,
                sections=sections,
                pages=[],
                tables=tables,
                metadata=metadata,
                warnings=warnings,
            )
        except Exception as exc:
            warnings.append(f"Markdown解析过程中出错: {exc}")
            return ParsedDocument(
                text=raw,
                metadata=metadata,
                warnings=warnings,
            )

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_front_matter(text: str) -> dict:
        """简单解析YAML front matter（不依赖yaml库）。"""
        result: dict = {}
        for line in text.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and value:
                    result[key] = value
        return result

    @staticmethod
    def _parse_content(
        content: str,
    ) -> tuple[list[ParsedSection], list[ParsedTable]]:
        """解析Markdown内容为章节和表格。"""
        sections: list[ParsedSection] = []
        tables: list[ParsedTable] = []
        order_index = 0

        lines = content.split("\n")
        i = 0

        current_title: str | None = None
        current_level = 0
        current_lines: list[str] = []

        def flush_section() -> None:
            nonlocal order_index
            text_content = "\n".join(current_lines).strip()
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

        while i < len(lines):
            line = lines[i]

            # --- 代码块 ---
            if _CODE_BLOCK_RE.match(line.strip()):
                code_lines: list[str] = []
                lang_hint = line.strip()[3:].strip() or None
                i += 1
                while i < len(lines) and not _CODE_BLOCK_RE.match(lines[i].strip()):
                    code_lines.append(lines[i])
                    i += 1
                if i < len(lines):
                    i += 1  # 跳过结束的 ```
                flush_section()
                current_title = f"代码块{f' ({lang_hint})' if lang_hint else ''}"
                current_level = 0
                current_lines = code_lines
                sections.append(
                    ParsedSection(
                        title=current_title,
                        section_type="code",
                        level=0,
                        order_index=order_index,
                        text_content="\n".join(code_lines),
                        metadata={"language": lang_hint} if lang_hint else {},
                    )
                )
                order_index += 1
                current_title = None
                current_lines = []
                continue

            # --- 表格 ---
            if _TABLE_ROW_RE.match(line.strip()):
                table_lines: list[str] = []
                while i < len(lines) and _TABLE_ROW_RE.match(lines[i].strip()):
                    table_lines.append(lines[i].strip())
                    i += 1
                parsed_table = MarkdownParser._parse_table(table_lines)
                if parsed_table is not None:
                    tables.append(parsed_table)
                flush_section()
                current_title = None
                current_lines = []
                continue

            # --- 标题 ---
            heading_match = _HEADING_RE.match(line)
            if heading_match:
                flush_section()
                current_level = len(heading_match.group(1))
                current_title = heading_match.group(2).strip()
                current_lines = []
                i += 1
                continue

            # --- 普通行 ---
            current_lines.append(line)
            i += 1

        flush_section()
        return sections, tables

    @staticmethod
    def _parse_table(table_lines: list[str]) -> ParsedTable | None:
        """将管道符分隔的Markdown表格转换为ParsedTable。"""
        if len(table_lines) < 2:
            return None

        def split_row(raw: str) -> list[str]:
            inner = raw.strip().strip("|")
            return [cell.strip() for cell in inner.split("|")]

        headers = split_row(table_lines[0])

        # 跳过分隔行（---|---|---）
        data_start = 1
        if len(table_lines) > 1 and _TABLE_SEPARATOR_RE.match(table_lines[1]):
            data_start = 2

        rows: list[list[str]] = []
        for row_line in table_lines[data_start:]:
            # 跳过可能的其他分隔行
            if _TABLE_SEPARATOR_RE.match(row_line):
                continue
            cells = split_row(row_line)
            rows.append(cells)

        # 生成文本表示
        text_parts: list[str] = []
        if headers:
            text_parts.append(" | ".join(headers))
            text_parts.append("-" * len(text_parts[0]))
        for row in rows:
            text_parts.append(" | ".join(row))
        text_representation = "\n".join(text_parts)

        return ParsedTable(
            headers=headers,
            rows=rows,
            text_representation=text_representation,
        )

    @staticmethod
    def _detect_language(text: str) -> str:
        """简单语言检测：含中文字符则判定为中文。"""
        chinese_count = len(_CHINESE_CHAR_RE.findall(text))
        if chinese_count > len(text) * 0.05:
            return "zh"
        return "en"

    @staticmethod
    def _count_words(text: str) -> int:
        """统计词数：中文按字符计数，英文按空格分词。"""
        chinese_chars = len(_CHINESE_CHAR_RE.findall(text))
        non_chinese = _CHINESE_CHAR_RE.sub(" ", text)
        english_words = len(non_chinese.split())
        return chinese_chars + english_words
