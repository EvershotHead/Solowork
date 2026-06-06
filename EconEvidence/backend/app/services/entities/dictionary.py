"""Entity dictionary management – load and query entity dictionaries."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class DictionaryEntry(BaseModel):
    """A single entry in the entity dictionary."""

    name: str
    entity_type: str
    normalized_name: str
    aliases: list[str] = []
    metadata: dict = {}


class EntityDictionary:
    """Load and manage entity dictionaries for lookup and matching."""

    def __init__(self, dictionary_path: Path | None = None):
        self.entries: list[DictionaryEntry] = []
        self._name_index: dict[str, DictionaryEntry] = {}
        self._alias_index: dict[str, DictionaryEntry] = {}
        if dictionary_path:
            self.load_dictionaries(dictionary_path)

    # ── Loading ─────────────────────────────────────────────────────────

    def load_dictionaries(self, path: Path) -> None:
        """Load all JSON files from the dictionary directory."""
        if not path.is_dir():
            logger.warning("Dictionary path does not exist: %s", path)
            return

        json_files = sorted(path.glob("*.json"))
        if not json_files:
            logger.warning("No JSON dictionary files found in %s", path)
            return

        for file_path in json_files:
            try:
                self.load_file(file_path)
            except Exception as exc:
                logger.error("Failed to load dictionary file %s: %s", file_path, exc)

        logger.info(
            "Loaded %d entries from %d dictionary files",
            len(self.entries),
            len(json_files),
        )

    def load_file(self, file_path: Path) -> None:
        """Load a single dictionary JSON file."""
        with file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        entries_data = data.get("entries", [])
        if not entries_data:
            logger.debug("No entries in %s", file_path.name)
            return

        for entry_data in entries_data:
            entry = DictionaryEntry(**entry_data)
            self._add_entry(entry)

    def _add_entry(self, entry: DictionaryEntry) -> None:
        """Add an entry and update indexes."""
        self.entries.append(entry)

        # Index by name (case-insensitive)
        key = entry.name.lower()
        self._name_index[key] = entry

        # Index by aliases (case-insensitive)
        for alias in entry.aliases:
            alias_key = alias.lower()
            self._alias_index[alias_key] = entry

    # ── Lookup ──────────────────────────────────────────────────────────

    def lookup(self, name: str) -> DictionaryEntry | None:
        """Look up entity by name or alias (case-insensitive)."""
        key = name.lower()
        return self._name_index.get(key) or self._alias_index.get(key)

    def get_entries_by_type(self, entity_type: str) -> list[DictionaryEntry]:
        """Get all entries of a given type."""
        return [e for e in self.entries if e.entity_type == entity_type]

    def get_all_names(self) -> list[str]:
        """Get all names and aliases for matching."""
        names: list[str] = []
        for entry in self.entries:
            names.append(entry.name)
            names.extend(entry.aliases)
        return names
