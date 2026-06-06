"""PolicyAttachmentService – download and register policy document attachments."""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.ids import ATTACHMENT_PREFIX, generate_id
from app.core.security import sanitize_filename
from app.models.policy_sync import PolicyAttachment
from app.repositories.policy_sync_repository import PolicySyncRepository
from app.services.ingestion.storage import StorageService
from app.services.policy.adapters.base import PolicyAttachmentCandidate
from app.services.policy.fetching.fetch_service import PolicyFetchService

logger = logging.getLogger(__name__)


class PolicyAttachmentService:
    """Download attachment files and register them as ``PolicyAttachment`` records."""

    def __init__(
        self,
        session: Session,
        sync_repo: PolicySyncRepository,
        storage_service: StorageService,
        settings: Settings,
    ) -> None:
        self.session = session
        self.sync_repo = sync_repo
        self.storage = storage_service
        self.settings = settings
        self.fetch_service = PolicyFetchService(settings)

    async def download_and_register_attachment(
        self,
        attachment_candidate: PolicyAttachmentCandidate,
        document_id: str,
        version_id: str,
    ) -> PolicyAttachment | None:
        """Download an attachment and persist it.

        Returns a ``PolicyAttachment`` record on success, or ``None`` on
        failure (errors are logged, not raised).
        """
        url = attachment_candidate.url
        try:
            content, content_type, warnings = await self.fetch_service.fetch_attachment(
                url=url,
                max_size_mb=self.settings.POLICY_ATTACHMENT_MAX_SIZE_MB,
            )
            if content is None:
                logger.warning(
                    "附件下载失败 document_id=%s url=%s warnings=%s",
                    document_id,
                    url,
                    warnings,
                )
                return None

            # Determine file name
            file_name = attachment_candidate.file_name or _extract_filename_from_url(url)
            safe_name = sanitize_filename(file_name)

            # Compute hashes
            file_hash = hashlib.sha256(content).hexdigest()

            # Save to storage
            storage_path = self.storage.save_original(
                document_id=document_id,
                version_id=version_id,
                file_name=safe_name,
                content=content,
            )

            # Determine MIME type
            mime_type = (
                attachment_candidate.mime_type
                or content_type
                or _guess_mime_from_name(safe_name)
            )

            # Create PolicyAttachment record
            attachment = self.sync_repo.create_attachment(
                attachment_id=generate_id(ATTACHMENT_PREFIX),
                document_id=document_id,
                version_id=version_id,
                source_url=url,
                file_name=safe_name,
                mime_type=mime_type,
                file_size=len(content),
                file_hash=file_hash,
                storage_path=str(storage_path),
                attachment_type=attachment_candidate.attachment_type,
                processing_status="downloaded",
                downloaded_at=datetime.now(timezone.utc),
            )
            self.session.flush()

            logger.info(
                "附件已注册 attachment_id=%s file_name=%s size=%d document_id=%s",
                attachment.attachment_id,
                safe_name,
                len(content),
                document_id,
            )
            return attachment

        except Exception as exc:
            logger.error(
                "附件处理异常 document_id=%s url=%s: %s",
                document_id,
                url,
                exc,
                exc_info=True,
            )
            return None

    async def close(self) -> None:
        """Close the underlying fetch service."""
        await self.fetch_service.close()


# ── Helpers ────────────────────────────────────────────────────────────────

def _extract_filename_from_url(url: str) -> str:
    """Best-effort extraction of a filename from a URL path."""
    from urllib.parse import urlparse, unquote
    parsed = urlparse(url)
    path = unquote(parsed.path)
    name = path.rsplit("/", 1)[-1] if "/" in path else path
    return name or "attachment"


_MIME_MAP: dict[str, str] = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain",
    ".html": "text/html",
    ".htm": "text/html",
    ".zip": "application/zip",
    ".rar": "application/x-rar-compressed",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def _guess_mime_from_name(file_name: str) -> str:
    """Guess MIME type from a file extension."""
    from pathlib import PurePosixPath
    ext = PurePosixPath(file_name).suffix.lower()
    return _MIME_MAP.get(ext, "application/octet-stream")
