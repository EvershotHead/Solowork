from __future__ import annotations

import re
from pathlib import Path

from .base import BaseDocumentParser, ParsedDocument, ParsedSection

_CHINESE_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
_SENTENCE_END_RE = re.compile(r"[。！？.!?\u2026]$")


class TextParser(BaseDocumentParser):
    parser_name: str = "text"
    parser_version: str = "1.0.0"
    supported_mime_types: list[str] = [
        "text/plain",
    ]
    supported_extensions: list[str] = [".txt", ".text"]

    def parse(self, file_path: Path, metadata: dict | None = None) -> ParsedDocument:
        metadata = metadata or {}
        warnings: list[str] = []

        # --- 读取文件 ---
        raw: str | None = None
        for encoding in ("utf-8", "latin-1"):
            try:
                raw = file_path.read_text(encoding=encoding)
                if encoding != "utf-8":
                    warnings.append(f"文件非UTF-8编码，已使用{encoding}回退读取")
                break
            except (UnicodeDecodeError, ValueError):
                continue
            except Exception as exc:
                return ParsedDocument(
                    warnings=[f"无法读取文本文件: {exc}"],
                    metadata=metadata,
                )

        if raw is None:
            return ParsedDocument(
                warnings=["无法以任何支持的编码读取文本文件"],
                metadata=metadata,
            )

        try:
            # --- 段落分割 ---
            paragraphs = self._split_paragraphs(raw)

            # --- 标题检测与章节构建 ---
            sections = self._build_sections(paragraphs)

            # --- 标题：取第一个检测到的标题，否则取第一行 ---
            title = None
            for sec in sections:
                if sec.title is not None:
                    title = sec.title
                    break
            if title is None and paragraphs:
                first_line = paragraphs[0].split("\n")[0].strip()
                if first_line and len(first_line) <= 200:
                    title = first_line

            # --- 语言检测 ---
            language = self._detect_language(raw)

            # --- 统计 ---
            word_count = self._count_words(raw)
            char_count = len(raw)

            metadata.update(
                {
                    "word_count": word_count,
                    "char_count": char_count,
                    "paragraph_count": len(paragraphs),
                }
            )

            return ParsedDocument(
                title=title,
                language=language,
                text=raw,
                sections=sections,
                pages=[],
                tables=[],
                metadata=metadata,
                warnings=warnings,
            )
        except Exception as exc:
            warnings.append(f"文本解析过程中出错: {exc}")
            return ParsedDocument(
                text=raw,
                metadata=metadata,
                warnings=warnings,
            )

    # ------------------------------------------------------------------
    # 内部辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _split_paragraphs(text: str) -> list[str]:
        """按空行分割段落。"""
        paragraphs: list[str] = []
        current: list[str] = []

        for line in text.split("\n"):
            if line.strip() == "":
                if current:
                    paragraphs.append("\n".join(current))
                    current = []
            else:
                current.append(line)

        if current:
            paragraphs.append("\n".join(current))

        return paragraphs

    @staticmethod
    def _is_heading(line: str) -> bool:
        """判断一行是否可能是标题。

        启发式规则：
        - 行较短（<= 80字符）
        - 不以句末标点结尾
        - 全大写 或 行较短且后续为空行
        """
        stripped = line.strip()
        if not stripped:
            return False
        if len(stripped) > 80:
            return False
        if _SENTENCE_END_RE.search(stripped):
            return False
        # 全大写英文
        if stripped.isupper() and any(c.isalpha() for c in stripped):
            return True
        # 短行（<= 50字符）且不含逗号等连接符
        if len(stripped) <= 50 and "," not in stripped and "，" not in stripped:
            return True
        return False

    @classmethod
    def _build_sections(cls, paragraphs: list[str]) -> list[ParsedSection]:
        """将段落组织为章节。"""
        sections: list[ParsedSection] = []
        order_index = 0

        for para in paragraphs:
            lines = para.split("\n")
            first_line = lines[0].strip() if lines else ""

            if cls._is_heading(first_line):
                # 标题行之后的其余内容作为正文
                body = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""
                sections.append(
                    ParsedSection(
                        title=first_line,
                        section_type="heading",
                        level=1,
                        order_index=order_index,
                        text_content=body,
                    )
                )
            else:
                sections.append(
                    ParsedSection(
                        title=None,
                        section_type="paragraph",
                        level=0,
                        order_index=order_index,
                        text_content=para.strip(),
                    )
                )
            order_index += 1

        return sections

    @staticmethod
    def _detect_language(text: str) -> str:
        """简单语言检测。"""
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
