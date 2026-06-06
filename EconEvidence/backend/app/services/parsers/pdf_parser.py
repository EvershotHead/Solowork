from __future__ import annotations

import re
from pathlib import Path

import fitz  # PyMuPDF

from .base import BaseDocumentParser, ParsedDocument, ParsedPage, ParsedSection

_CHINESE_HEADING_RE = re.compile(r"^[一二三四五六七八九十]+[、．.]")
_NUMBERED_HEADING_RE = re.compile(r"^(\d+\.(\d+\.)*)\s")
_MIN_TEXT_PER_PAGE = 50  # chars – below this a page is considered "empty"


class PDFParser(BaseDocumentParser):
    parser_name: str = "pdf"
    parser_version: str = "1.0.0"
    supported_mime_types: list[str] = ["application/pdf"]
    supported_extensions: list[str] = [".pdf"]

    def parse(self, file_path: Path, metadata: dict | None = None) -> ParsedDocument:
        metadata = metadata or {}
        warnings: list[str] = []
        pages: list[ParsedPage] = []
        sections: list[ParsedSection] = []
        title: str | None = None
        full_text_parts: list[str] = []

        try:
            doc = fitz.open(str(file_path))
        except Exception as exc:
            return ParsedDocument(
                title=None,
                text="",
                warnings=[f"无法打开PDF文件: {exc}"],
                metadata=metadata,
            )

        try:
            page_count = len(doc)

            # --- 逐页提取文本 ---
            for page_index in range(page_count):
                page = doc[page_index]
                page_text = page.get_text("text")
                pages.append(
                    ParsedPage(
                        page_number=page_index + 1,
                        text=page_text,
                        metadata={},
                    )
                )
                full_text_parts.append(page_text)

            full_text = "\n".join(full_text_parts)

            # --- 标题检测：从第一页中找最大字体的文本行 ---
            if page_count > 0:
                title = self._extract_title(doc[0])

            # --- 章节检测 ---
            sections = self._detect_sections(pages)

            # --- 扫描PDF检测 ---
            total_chars = len(full_text.strip())
            empty_pages = sum(
                1 for p in pages if len(p.text.strip()) < _MIN_TEXT_PER_PAGE
            )
            ocr_required = False

            if page_count > 0 and total_chars < page_count * _MIN_TEXT_PER_PAGE:
                ocr_required = True
                warnings.append(
                    f"PDF可能为扫描件：共{page_count}页但仅提取到{total_chars}个字符，建议启用OCR"
                )
            elif page_count > 2 and empty_pages / page_count > 0.6:
                ocr_required = True
                warnings.append(
                    f"PDF可能为扫描件：{empty_pages}/{page_count}页文本极少，建议启用OCR"
                )

            # --- 统计信息 ---
            char_count = len(full_text)
            word_count = self._count_words(full_text)

            metadata.update(
                {
                    "page_count": page_count,
                    "word_count": word_count,
                    "char_count": char_count,
                    "empty_pages": empty_pages,
                }
            )

            return ParsedDocument(
                title=title,
                language=self._detect_language(full_text),
                text=full_text,
                sections=sections,
                pages=pages,
                tables=[],
                metadata=metadata,
                warnings=warnings,
                ocr_required=ocr_required,
            )
        except Exception as exc:
            warnings.append(f"PDF解析过程中出错: {exc}")
            return ParsedDocument(
                title=title,
                text="\n".join(full_text_parts),
                sections=sections,
                pages=pages,
                metadata=metadata,
                warnings=warnings,
            )
        finally:
            doc.close()

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_title(first_page: fitz.Page) -> str | None:
        """从第一页提取标题：找最大字体的短文本行。"""
        blocks = first_page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)[
            "blocks"
        ]
        candidates: list[tuple[float, str]] = []  # (font_size, text)

        for block in blocks:
            if block["type"] != 0:  # 只处理文本块
                continue
            for line in block.get("lines", []):
                line_text = ""
                max_font_size = 0.0
                for span in line.get("spans", []):
                    line_text += span.get("text", "")
                    font_size = span.get("size", 0.0)
                    if font_size > max_font_size:
                        max_font_size = font_size
                line_text = line_text.strip()
                if line_text and max_font_size > 0:
                    candidates.append((max_font_size, line_text))

        if not candidates:
            return None

        # 按字体大小降序排列，取最大的短行作为标题
        candidates.sort(key=lambda x: x[0], reverse=True)
        for font_size, text in candidates:
            if len(text) <= 200 and len(text) > 1:
                return text

        return None

    @staticmethod
    def _detect_sections(pages: list[ParsedPage]) -> list[ParsedSection]:
        """基于文本特征检测章节。"""
        sections: list[ParsedSection] = []
        order_index = 0

        for page in pages:
            lines = page.text.split("\n")
            current_section_lines: list[str] = []
            current_title: str | None = None
            current_level = 0

            for line in lines:
                stripped = line.strip()
                if not stripped:
                    continue

                is_heading = False
                heading_level = 0

                # 中文编号标题
                if _CHINESE_HEADING_RE.match(stripped):
                    is_heading = True
                    heading_level = 1
                # 阿拉伯数字编号标题
                elif _NUMBERED_HEADING_RE.match(stripped):
                    is_heading = True
                    dot_count = stripped.split()[0].count(".")
                    heading_level = min(dot_count, 5)

                if is_heading:
                    # 保存之前的章节
                    if current_section_lines or current_title is not None:
                        sections.append(
                            ParsedSection(
                                title=current_title,
                                section_type="heading",
                                level=current_level,
                                order_index=order_index,
                                text_content="\n".join(current_section_lines).strip(),
                                page_start=page.page_number,
                                page_end=page.page_number,
                            )
                        )
                        order_index += 1

                    current_title = stripped
                    current_level = heading_level
                    current_section_lines = []
                else:
                    current_section_lines.append(stripped)

            # 保存页面末尾的章节
            if current_section_lines or current_title is not None:
                sections.append(
                    ParsedSection(
                        title=current_title,
                        section_type="heading",
                        level=current_level,
                        order_index=order_index,
                        text_content="\n".join(current_section_lines).strip(),
                        page_start=page.page_number,
                        page_end=page.page_number,
                    )
                )
                order_index += 1

        return sections

    @staticmethod
    def _count_words(text: str) -> int:
        """统计词数：中文按字符计数，英文按空格分词。"""
        chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
        non_chinese = re.sub(r"[\u4e00-\u9fff]", " ", text)
        english_words = len(non_chinese.split())
        return chinese_chars + english_words

    @staticmethod
    def _detect_language(text: str) -> str:
        """简单语言检测：含中文字符则判定为中文。"""
        chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
        if chinese_chars > len(text) * 0.05:
            return "zh"
        return "en"
