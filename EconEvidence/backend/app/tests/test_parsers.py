"""Test document parsers – Markdown, Text, HTML, CSV, PDF, and parser registry."""

import pytest
from pathlib import Path

from app.services.parsers import (
    get_parser,
    PARSER_REGISTRY,
    MarkdownParser,
    TextParser,
    HTMLParser,
    CSVParser,
    PDFParser,
)
from app.services.parsers.base import ParsedDocument


class TestMarkdownParser:
    """Test MarkdownParser with various markdown content."""

    def test_markdown_parser(self, tmp_path):
        md_content = """# 主标题

这是第一段内容。

## 第二章

这是第二章的内容，包含一些中文文本。

| 指标 | 数值 | 变化 |
|------|------|------|
| GDP | 126万亿 | +5.2% |
| CPI | 2.1% | +0.3% |

### 子章节

更多内容在这里。
"""
        md_file = tmp_path / "test.md"
        md_file.write_text(md_content, encoding="utf-8")

        parser = MarkdownParser()
        result = parser.parse(md_file)

        assert isinstance(result, ParsedDocument)
        assert result.title == "主标题"
        assert result.language == "zh"
        assert len(result.sections) > 0
        assert len(result.tables) > 0
        # Check that the table was parsed
        table = result.tables[0]
        assert "指标" in table.headers
        assert len(table.rows) >= 2

    def test_markdown_parser_with_front_matter(self, tmp_path):
        md_content = """---
title: 自定义标题
author: 测试
---

# 实际标题

正文内容。
"""
        md_file = tmp_path / "frontmatter.md"
        md_file.write_text(md_content, encoding="utf-8")

        parser = MarkdownParser()
        result = parser.parse(md_file)

        assert result.title == "自定义标题"


class TestTextParser:
    """Test TextParser with plain text content."""

    def test_text_parser(self, tmp_path):
        text_content = """经济监测预警报告

本报告对当前宏观经济形势进行了分析。

第一部分：总体判断
国民经济持续回升向好，高质量发展扎实推进。

第二部分：风险因素
当前经济运行中存在的主要风险包括外部环境不确定性上升。
"""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text(text_content, encoding="utf-8")

        parser = TextParser()
        result = parser.parse(txt_file)

        assert isinstance(result, ParsedDocument)
        assert result.language == "zh"
        assert len(result.sections) > 0
        assert len(result.text) > 0
        # Check that text content is preserved
        assert "经济监测预警报告" in result.text


class TestHTMLParser:
    """Test HTMLParser with HTML content, including script/style removal."""

    def test_html_parser(self, tmp_path):
        html_content = """<!DOCTYPE html>
<html lang="zh">
<head>
    <title>测试页面</title>
    <script>var malicious = 'code';</script>
    <style>body { color: red; }</style>
</head>
<body>
    <main>
        <h1>经济政策分析</h1>
        <p>这是一段正文内容，包含经济分析。</p>
        <h2>第一章</h2>
        <p>第一章的详细内容。</p>
        <table>
            <thead><tr><th>年份</th><th>GDP增速</th></tr></thead>
            <tbody><tr><td>2023</td><td>5.2%</td></tr></tbody>
        </table>
    </main>
</body>
</html>
"""
        html_file = tmp_path / "test.html"
        html_file.write_text(html_content, encoding="utf-8")

        parser = HTMLParser()
        result = parser.parse(html_file)

        assert isinstance(result, ParsedDocument)
        assert result.title == "测试页面"
        # Script and style content should be removed
        assert "malicious" not in result.text
        assert "color: red" not in result.text
        # Main content should be preserved
        assert "经济政策分析" in result.text
        assert len(result.sections) > 0
        assert len(result.tables) > 0


class TestCSVParser:
    """Test CSVParser with CSV content and schema description."""

    def test_csv_parser(self, tmp_path):
        csv_content = """年份,GDP增速,CPI
2021,8.4%,0.9%
2022,3.0%,2.0%
2023,5.2%,0.2%
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        parser = CSVParser()
        result = parser.parse(csv_file)

        assert isinstance(result, ParsedDocument)
        assert len(result.tables) > 0
        # Check schema description exists
        assert "CSV dataset" in result.text or "rows" in result.text.lower()
        # Check sections include Schema info
        schema_sections = [s for s in result.sections if s.title == "Schema"]
        assert len(schema_sections) > 0
        # Check table headers
        table = result.tables[0]
        assert "年份" in table.headers
        assert "GDP增速" in table.headers


class TestPDFParser:
    """Test PDFParser behavior for missing files."""

    def test_pdf_parser_nonexistent(self, tmp_path):
        parser = PDFParser()
        nonexistent = tmp_path / "nonexistent.pdf"
        result = parser.parse(nonexistent)

        assert isinstance(result, ParsedDocument)
        assert len(result.warnings) > 0
        assert any("无法打开" in w or "无法" in w for w in result.warnings)


class TestParserRegistry:
    """Test get_parser function and parser registry."""

    def test_unsupported_format(self):
        parser = get_parser(".xyz")
        assert parser is None

    def test_get_parser_by_extension(self):
        # Test each known extension
        assert isinstance(get_parser(".md"), MarkdownParser)
        assert isinstance(get_parser(".txt"), TextParser)
        assert isinstance(get_parser(".html"), HTMLParser)
        assert isinstance(get_parser(".csv"), CSVParser)
        assert isinstance(get_parser(".pdf"), PDFParser)

        # Test alternate extensions
        assert isinstance(get_parser(".markdown"), MarkdownParser)
        assert isinstance(get_parser(".htm"), HTMLParser)
        assert isinstance(get_parser(".tsv"), CSVParser)

    def test_get_parser_by_mime_type(self):
        # Unknown extension but known MIME type
        parser = get_parser(".unknown", mime_type="text/markdown")
        assert isinstance(parser, MarkdownParser)

        parser = get_parser(".unknown", mime_type="text/plain")
        assert isinstance(parser, TextParser)

        parser = get_parser(".unknown", mime_type="text/html")
        assert isinstance(parser, HTMLParser)

        parser = get_parser(".unknown", mime_type="text/csv")
        assert isinstance(parser, CSVParser)

        # Both unknown
        parser = get_parser(".unknown", mime_type="application/unknown")
        assert parser is None
