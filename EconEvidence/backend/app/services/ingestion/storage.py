"""StorageService – local file-system storage for document artifacts."""

from __future__ import annotations

import hashlib
from pathlib import Path

from app.core.config import Settings
from app.core.security import sanitize_filename


class StorageService:
    """Manage local file-system storage for original, parsed, and text files."""

    def __init__(self, settings: Settings) -> None:
        self.storage_root = Path(settings.STORAGE_ROOT)
        self._ensure_directories()

    # ── Directory setup ───────────────────────────────────────────────────

    def _ensure_directories(self) -> None:
        """Create storage directories if they don't exist."""
        for subdir in ("originals", "parsed", "text", "temp"):
            (self.storage_root / subdir).mkdir(parents=True, exist_ok=True)

    # ── Save operations ───────────────────────────────────────────────────

    def save_original(
        self,
        document_id: str,
        version_id: str,
        file_name: str,
        content: bytes,
    ) -> Path:
        """Save original uploaded file.

        - Sanitize file_name using security.sanitize_filename
        - Create directory: originals/{document_id}/{version_id}/
        - Save file with sanitized name
        - Return the saved file path
        - Prevent path traversal
        """
        safe_name = sanitize_filename(file_name)
        dest_dir = self._safe_path(self.storage_root / "originals", document_id, version_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        file_path = self._safe_path(dest_dir, safe_name)
        file_path.write_bytes(content)
        return file_path

    def save_parsed(
        self,
        document_id: str,
        version_id: str,
        parsed_data: str,
    ) -> Path:
        """Save parsed document JSON.

        - Create directory: parsed/{document_id}/{version_id}/
        - Save as document.json
        """
        dest_dir = self._safe_path(self.storage_root / "parsed", document_id, version_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        file_path = dest_dir / "document.json"
        file_path.write_text(parsed_data, encoding="utf-8")
        return file_path

    def save_text(
        self,
        document_id: str,
        version_id: str,
        text: str,
    ) -> Path:
        """Save extracted raw text.

        - Create directory: text/{document_id}/{version_id}/
        - Save as content.txt
        """
        dest_dir = self._safe_path(self.storage_root / "text", document_id, version_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        file_path = dest_dir / "content.txt"
        file_path.write_text(text, encoding="utf-8")
        return file_path

    # ── Path retrieval ────────────────────────────────────────────────────

    def get_original_path(
        self, document_id: str, version_id: str, file_name: str
    ) -> Path:
        """Get path to original file."""
        safe_name = sanitize_filename(file_name)
        return self._safe_path(
            self.storage_root / "originals", document_id, version_id, safe_name
        )

    def get_parsed_path(self, document_id: str, version_id: str) -> Path:
        """Get path to parsed JSON."""
        return self._safe_path(
            self.storage_root / "parsed", document_id, version_id, "document.json"
        )

    def get_text_path(self, document_id: str, version_id: str) -> Path:
        """Get path to text file."""
        return self._safe_path(
            self.storage_root / "text", document_id, version_id, "content.txt"
        )

    # ── Utilities ─────────────────────────────────────────────────────────

    def file_exists(self, path: Path) -> bool:
        """Check if file exists."""
        return path.is_file()

    def compute_file_hash(self, file_path: Path) -> str:
        """Compute SHA-256 hash of file."""
        h = hashlib.sha256()
        with open(file_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    # ── Path safety ───────────────────────────────────────────────────────

    def _safe_path(self, base: Path, *parts: str) -> Path:
        """Safely join path parts, preventing path traversal.

        - Resolve the final path
        - Verify it's still under base directory
        - Raise ValueError if path traversal detected
        """
        # Build the candidate path.
        candidate = base
        for part in parts:
            candidate = candidate / part

        resolved = candidate.resolve()
        base_resolved = base.resolve()

        if not str(resolved).startswith(str(base_resolved)):
            raise ValueError(
                f"Path traversal detected: '{resolved}' is outside '{base_resolved}'"
            )
        return resolved
