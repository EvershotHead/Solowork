"""文档解析器模块。

提供多种文件格式的解析能力，包括 PDF、Markdown、HTML、纯文本和 CSV。
"""

from __future__ import annotations

from pathlib import Path

from .base import BaseDocumentParser, ParsedDocument, ParsedPage, ParsedSection, ParsedTable
from .csv_parser import CSVParser
from .html_parser import HTMLParser
from .markdown_parser import MarkdownParser
from .pdf_parser import PDFParser
from .text_parser import TextParser

__all__ = [
    "BaseDocumentParser",
    "CSVParser",
    "HTMLParser",
    "MarkdownParser",
    "ParsedDocument",
    "ParsedPage",
    "ParsedSection",
    "ParsedTable",
    "PDFParser",
    "TextParser",
    "get_parser",
    "PARSER_REGISTRY",
]

# 扩展名 -> 解析器类
PARSER_REGISTRY: dict[str, type[BaseDocumentParser]] = {
    ".pdf": PDFParser,
    ".md": MarkdownParser,
    ".markdown": MarkdownParser,
    ".mkd": MarkdownParser,
    ".txt": TextParser,
    ".text": TextParser,
    ".html": HTMLParser,
    ".htm": HTMLParser,
    ".xhtml": HTMLParser,
    ".csv": CSVParser,
    ".tsv": CSVParser,
}

# MIME类型 -> 解析器类
_MIME_REGISTRY: dict[str, type[BaseDocumentParser]] = {
    "application/pdf": PDFParser,
    "text/markdown": MarkdownParser,
    "text/x-markdown": MarkdownParser,
    "text/plain": TextParser,
    "text/html": HTMLParser,
    "application/xhtml+xml": HTMLParser,
    "text/csv": CSVParser,
    "application/csv": CSVParser,
    "text/tab-separated-values": CSVParser,
}


def get_parser(
    file_extension: str,
    mime_type: str | None = None,
) -> BaseDocumentParser | None:
    """根据文件扩展名或MIME类型获取对应的解析器实例。

    Args:
        file_extension: 文件扩展名（含点号，如 ".pdf"）。
        mime_type: 可选的MIME类型。

    Returns:
        对应的解析器实例，未找到则返回 None。
    """
    ext = file_extension.lower()

    # 优先按扩展名匹配
    parser_cls = PARSER_REGISTRY.get(ext)
    if parser_cls is not None:
        return parser_cls()

    # 按MIME类型匹配
    if mime_type is not None:
        parser_cls = _MIME_REGISTRY.get(mime_type)
        if parser_cls is not None:
            return parser_cls()

    return None
