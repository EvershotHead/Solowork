from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel


class ParsedPage(BaseModel):
    page_number: int
    text: str
    metadata: dict = {}


class ParsedTable(BaseModel):
    caption: str | None = None
    headers: list[str] = []
    rows: list[list[str]] = []
    text_representation: str = ""


class ParsedSection(BaseModel):
    title: str | None = None
    section_type: str = "unknown"
    level: int = 0
    order_index: int = 0
    text_content: str = ""
    page_start: int | None = None
    page_end: int | None = None
    metadata: dict = {}


class ParsedDocument(BaseModel):
    title: str | None = None
    language: str | None = None
    text: str = ""
    sections: list[ParsedSection] = []
    pages: list[ParsedPage] = []
    tables: list[ParsedTable] = []
    metadata: dict = {}
    warnings: list[str] = []
    ocr_required: bool = False


class BaseDocumentParser(ABC):
    parser_name: str
    parser_version: str
    supported_mime_types: list[str]
    supported_extensions: list[str]

    @abstractmethod
    def parse(self, file_path: Path, metadata: dict | None = None) -> ParsedDocument:
        ...

    def can_parse(self, file_path: Path, mime_type: str | None = None) -> bool:
        extension_match = file_path.suffix.lower() in self.supported_extensions
        mime_match = mime_type is not None and mime_type in self.supported_mime_types
        return extension_match or mime_match
