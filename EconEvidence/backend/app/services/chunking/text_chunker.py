"""TextChunker – split text into overlapping chunks for embedding / search."""

from __future__ import annotations

import re

from pydantic import BaseModel


class ChunkData(BaseModel):
    """Data for creating a DocumentChunk record."""

    chunk_index: int
    text_content: str
    token_estimate: int = 0
    page_start: int | None = None
    page_end: int | None = None
    char_start: int | None = None
    char_end: int | None = None
    section_index: int | None = None  # index into sections list
    metadata: dict = {}


class TextChunker:
    """Split text into overlapping chunks.

    The chunker prefers paragraph boundaries, then sentence boundaries,
    then character boundaries when sections are too long.
    """

    def __init__(
        self,
        chunk_size: int = 1000,  # target 800-1200 chars
        chunk_overlap: int = 150,  # target 100-200 chars
        min_chunk_size: int = 100,  # don't create tiny chunks
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    # ── Public API ────────────────────────────────────────────────────────

    def chunk_text(
        self, text: str, sections: list | None = None
    ) -> list[ChunkData]:
        """Split text into chunks.

        - If sections provided, try not to split across sections
        - Within a section, split at paragraph boundaries when possible
        - Apply overlap between consecutive chunks
        - Estimate tokens as len(text) / 4 (rough estimate)
        - Track char_start and char_end relative to full text
        """
        if not text:
            return []

        chunks: list[ChunkData] = []
        chunk_index = 0

        if sections:
            chunks = self._chunk_with_sections(text, sections)
        else:
            chunks = self._chunk_plain(text)

        # Assign sequential chunk_index and token estimates.
        for idx, chunk in enumerate(chunks):
            chunk.chunk_index = idx
            chunk.token_estimate = self._estimate_tokens(chunk.text_content)

        # Merge tiny trailing chunks into the previous one.
        chunks = self._merge_tiny_chunks(chunks)

        return chunks

    # ── Section-aware chunking ────────────────────────────────────────────

    def _chunk_with_sections(
        self, text: str, sections: list
    ) -> list[ChunkData]:
        """Chunk text while respecting section boundaries."""
        from app.services.chunking.section_splitter import SectionData

        chunks: list[ChunkData] = []
        char_offset = 0

        for sec_idx, section in enumerate(sections):
            if isinstance(section, SectionData):
                sec_text = section.text_content
            else:
                sec_text = getattr(section, "text_content", "")

            if not sec_text:
                continue

            # Locate section text in the full document.
            sec_start = text.find(sec_text, char_offset)
            if sec_start == -1:
                # Fallback: use running offset.
                sec_start = char_offset
            sec_end = sec_start + len(sec_text)

            # If the section fits in one chunk, keep it whole.
            if len(sec_text) <= self.chunk_size:
                chunks.append(
                    ChunkData(
                        chunk_index=0,  # reassigned later
                        text_content=sec_text,
                        page_start=section.page_start if hasattr(section, "page_start") else None,
                        page_end=section.page_end if hasattr(section, "page_end") else None,
                        char_start=sec_start,
                        char_end=sec_end,
                        section_index=sec_idx,
                        metadata={},
                    )
                )
            else:
                # Split the section into sub-chunks.
                sub_texts = self._split_section(sec_text)
                sub_offset = sec_start
                for sub_text in sub_texts:
                    sub_end = sub_offset + len(sub_text)
                    chunks.append(
                        ChunkData(
                            chunk_index=0,
                            text_content=sub_text,
                            page_start=section.page_start if hasattr(section, "page_start") else None,
                            page_end=section.page_end if hasattr(section, "page_end") else None,
                            char_start=sub_offset,
                            char_end=sub_end,
                            section_index=sec_idx,
                            metadata={},
                        )
                    )
                    sub_offset = sub_end

            char_offset = sec_end

        # Apply overlap between consecutive chunks.
        self._apply_overlap(chunks, text)

        return chunks

    # ── Plain (section-less) chunking ─────────────────────────────────────

    def _chunk_plain(self, text: str) -> list[ChunkData]:
        """Chunk text without section information."""
        sub_texts = self._split_section(text)
        chunks: list[ChunkData] = []
        offset = 0

        for sub_text in sub_texts:
            chunks.append(
                ChunkData(
                    chunk_index=0,
                    text_content=sub_text,
                    char_start=offset,
                    char_end=offset + len(sub_text),
                    metadata={},
                )
            )
            offset += len(sub_text)

        self._apply_overlap(chunks, text)
        return chunks

    # ── Core splitting logic ──────────────────────────────────────────────

    def _split_section(self, text: str) -> list[str]:
        """Split a single section's text into chunk-sized pieces.

        Prefer splitting at paragraph boundaries (double newline).
        If a paragraph is too long, split at sentence boundaries.
        If a sentence is too long, split at character boundary.
        """
        if len(text) <= self.chunk_size:
            return [text]

        paragraphs = re.split(r"(\n{2,})", text)
        # paragraphs includes separators; merge them back.
        merged_paragraphs: list[str] = []
        i = 0
        while i < len(paragraphs):
            para = paragraphs[i]
            # If the next element is a separator, merge it.
            if i + 1 < len(paragraphs) and re.match(r"\n{2,}", paragraphs[i + 1]):
                para += paragraphs[i + 1]
                i += 2
            else:
                i += 1
            if para.strip():
                merged_paragraphs.append(para)

        # Build chunks by accumulating paragraphs.
        chunks: list[str] = []
        current = ""

        for para in merged_paragraphs:
            # If adding this paragraph exceeds chunk_size, flush current.
            if current and len(current) + len(para) > self.chunk_size:
                chunks.append(current)
                current = para
            else:
                current += para

            # If current itself is too big, split it further.
            while len(current) > self.chunk_size:
                split_pos = self._find_split_point(current, self.chunk_size)
                chunks.append(current[:split_pos])
                current = current[split_pos:]

        if current.strip():
            chunks.append(current)

        return chunks if chunks else [text]

    def _find_split_point(self, text: str, target: int) -> int:
        """Find a good split point in *text* near *target* characters.

        Try sentence boundary first, then character boundary.
        """
        # Look for sentence-ending punctuation near the target.
        search_start = max(0, target - 200)
        search_end = min(len(text), target + 200)

        # Try sentence boundaries (。！？.!? followed by space or end).
        sentence_re = re.compile(r"[。！？.!?][\s]")
        best = -1
        for m in sentence_re.finditer(text, search_start, search_end):
            pos = m.end()
            if pos <= target + 100:
                best = pos

        if best > 0:
            return best

        # Fallback: character boundary at target.
        return min(target, len(text))

    # ── Overlap ───────────────────────────────────────────────────────────

    def _apply_overlap(self, chunks: list[ChunkData], full_text: str) -> None:
        """Prepend overlap from the previous chunk to each chunk's text."""
        for i in range(1, len(chunks)):
            prev = chunks[i - 1]
            overlap_text = prev.text_content[-self.chunk_overlap :]
            # Only add overlap if it doesn't make the chunk too large.
            if len(overlap_text) + len(chunks[i].text_content) <= self.chunk_size * 1.3:
                chunks[i].text_content = overlap_text + chunks[i].text_content
                # Adjust char_start to account for overlap.
                if chunks[i].char_start is not None:
                    chunks[i].char_start = max(
                        0, chunks[i].char_start - len(overlap_text)
                    )

    # ── Tiny chunk merging ────────────────────────────────────────────────

    def _merge_tiny_chunks(self, chunks: list[ChunkData]) -> list[ChunkData]:
        """Merge trailing chunks that are smaller than min_chunk_size."""
        if len(chunks) <= 1:
            return chunks

        result = [chunks[0]]
        for chunk in chunks[1:]:
            if (
                len(chunk.text_content) < self.min_chunk_size
                and result
            ):
                result[-1].text_content += chunk.text_content
                result[-1].char_end = chunk.char_end
                if chunk.page_end is not None:
                    result[-1].page_end = chunk.page_end
            else:
                result.append(chunk)

        return result

    # ── Token estimation ──────────────────────────────────────────────────

    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimate: Chinese chars count as ~1 token each,
        English words count as ~1 token each."""
        # Count CJK characters.
        cjk_count = sum(
            1 for ch in text if "\u4e00" <= ch <= "\u9fff" or "\u3400" <= ch <= "\u4dbf"
        )
        # For the remaining text, estimate words by splitting on whitespace.
        non_cjk_text = re.sub(r"[\u4e00-\u9fff\u3400-\u4dbf]", " ", text)
        word_count = len(non_cjk_text.split())
        return cjk_count + word_count
