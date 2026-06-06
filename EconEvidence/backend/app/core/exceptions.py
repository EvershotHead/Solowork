"""Custom exception classes and standardised error response builder."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any


# ── Base exception ────────────────────────────────────────────────────────

class AppException(Exception):
    """Base application exception.

    Every subclass carries an ``error_code``, human-readable ``message``,
    optional ``details`` dict, and an HTTP ``status_code``.
    """

    error_code: str = "APP_ERROR"
    message: str = "An unexpected error occurred"
    status_code: int = 500
    details: dict[str, Any] | None = None

    def __init__(
        self,
        message: str | None = None,
        details: dict[str, Any] | None = None,
        status_code: int | None = None,
    ) -> None:
        if message is not None:
            self.message = message
        if details is not None:
            self.details = details
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.message)


# ── Validation / input errors ─────────────────────────────────────────────

class ValidationError(AppException):
    error_code = "VALIDATION_ERROR"
    message = "Request validation failed"
    status_code = 422


class FileTooLargeError(AppException):
    error_code = "FILE_TOO_LARGE"
    message = "Uploaded file exceeds the maximum allowed size"
    status_code = 413


class UnsupportedFileTypeError(AppException):
    error_code = "UNSUPPORTED_FILE_TYPE"
    message = "This file type is not allowed"
    status_code = 415


# ── Source errors ─────────────────────────────────────────────────────────

class SourceNotFoundError(AppException):
    error_code = "SOURCE_NOT_FOUND"
    message = "Source not found"
    status_code = 404


class SourceDisabledError(AppException):
    error_code = "SOURCE_DISABLED"
    message = "Source is disabled"
    status_code = 403


# ── URL import errors ─────────────────────────────────────────────────────

class UrlNotAllowedError(AppException):
    error_code = "URL_NOT_ALLOWED"
    message = "This URL scheme or host is not allowed"
    status_code = 400


class SSRFBlockedError(AppException):
    error_code = "SSRF_BLOCKED"
    message = "Request blocked: target resolves to a private or reserved address"
    status_code = 400


class DownloadFailedError(AppException):
    error_code = "DOWNLOAD_FAILED"
    message = "Failed to download the requested URL"
    status_code = 502


# ── Document errors ───────────────────────────────────────────────────────

class DocumentParseFailedError(AppException):
    error_code = "DOCUMENT_PARSE_FAILED"
    message = "Failed to parse the document"
    status_code = 422


class DocumentNotFoundError(AppException):
    error_code = "DOCUMENT_NOT_FOUND"
    message = "Document not found"
    status_code = 404


class DuplicateDocumentError(AppException):
    error_code = "DUPLICATE_DOCUMENT"
    message = "A document with the same content already exists"
    status_code = 409


# ── Pipeline errors ───────────────────────────────────────────────────────

class IngestionFailedError(AppException):
    error_code = "INGESTION_FAILED"
    message = "Document ingestion pipeline failed"
    status_code = 500


class SearchFailedError(AppException):
    error_code = "SEARCH_FAILED"
    message = "Search operation failed"
    status_code = 500


# ── Catch-all ─────────────────────────────────────────────────────────────

class InternalError(AppException):
    error_code = "INTERNAL_ERROR"
    message = "An internal server error occurred"
    status_code = 500


# ── Error response builder ────────────────────────────────────────────────

def error_response(
    exc: AppException,
    request_id: str | None = None,
) -> dict[str, Any]:
    """Return a standardised error payload.

    Structure::

        {
            "error": {
                "code": "...",
                "message": "...",
                "details": {},
                "request_id": "...",
                "timestamp": "..."
            }
        }
    """
    return {
        "error": {
            "code": exc.error_code,
            "message": exc.message,
            "details": exc.details or {},
            "request_id": request_id or str(uuid.uuid4()),
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        },
    }
