"""Security and sanitisation utilities."""

from __future__ import annotations

import hashlib
import ipaddress
import re
import unicodedata
from pathlib import Path, PurePosixPath

from app.core.exceptions import (
    FileTooLargeError,
    UnsupportedFileTypeError,
    UrlNotAllowedError,
    SSRFBlockedError,
)


# ── Filename sanitisation ─────────────────────────────────────────────────

_UNSAFE_CHARS = re.compile(r"[^\w.\-]")
_PATH_SEPARATORS = re.compile(r"[/\\]")


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """Return a sanitised version of *filename* safe for filesystem use.

    * Strips path separators and leading dots (no hidden / traversal).
    * Replaces non-word characters (except ``.`` and ``-``) with ``_``.
    * Limits total length to *max_length*.
    """
    # Remove any path component the caller may have included.
    name = _PATH_SEPARATORS.sub("", filename)

    # Collapse leading dots so we never create hidden / relative paths.
    name = name.lstrip(".")

    # Replace unsafe characters.
    name = _UNSAFE_CHARS.sub("_", name)

    # Ensure the name is not empty after sanitisation.
    if not name:
        name = "unnamed"

    # Truncate while preserving the file extension if possible.
    if len(name) > max_length:
        stem, dot, ext = name.rpartition(".")
        if dot and len(ext) <= 16:
            stem = stem[: max_length - len(ext) - 1]
            name = f"{stem}.{ext}"
        else:
            name = name[:max_length]

    return name


# ── File validation ───────────────────────────────────────────────────────

def validate_file_extension(filename: str, allowed_extensions: list[str]) -> str:
    """Check that *filename* ends with one of *allowed_extensions*.

    Returns the normalised extension on success; raises
    :class:`UnsupportedFileTypeError` on failure.
    """
    ext = PurePosixPath(filename).suffix.lower()
    normalised = [e.lower() for e in allowed_extensions]
    if ext not in normalised:
        raise UnsupportedFileTypeError(
            message=f"File extension '{ext}' is not allowed. Allowed: {normalised}",
            details={"extension": ext, "allowed": normalised},
        )
    return ext


def validate_file_size(size_bytes: int, max_mb: int) -> None:
    """Raise :class:`FileTooLargeError` when *size_bytes* exceeds *max_mb*."""
    if size_bytes > max_mb * 1024 * 1024:
        raise FileTooLargeError(
            message=f"File size {size_bytes} bytes exceeds limit of {max_mb} MB",
            details={"size_bytes": size_bytes, "max_mb": max_mb},
        )


# ── URL / SSRF protection ────────────────────────────────────────────────

_BLOCKED_SCHEMES = frozenset({"file", "ftp", "ftps", "data", "javascript", "vbscript"})
_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "::1", "[::1]"})


def is_url_allowed(url: str) -> bool:
    """Return ``True`` only for ``http`` / ``https`` URLs that do not target
    private, loopback, or reserved addresses.

    Raises :class:`UrlNotAllowedError` for bad schemes and
    :class:`SSRFBlockedError` for private/resolved targets.
    """
    from urllib.parse import urlparse

    parsed = urlparse(url)

    # Scheme check.
    if parsed.scheme not in ("http", "https"):
        raise UrlNotAllowedError(
            message=f"URL scheme '{parsed.scheme}' is not allowed. Only http/https are permitted.",
            details={"scheme": parsed.scheme},
        )

    hostname = (parsed.hostname or "").lower()

    # Obvious loopback / wildcard.
    if hostname in _LOOPBACK_HOSTS:
        raise SSRFBlockedError(
            message=f"Requests to '{hostname}' are blocked.",
            details={"hostname": hostname},
        )

    # IP-based checks.
    try:
        addr = ipaddress.ip_address(hostname)
        if is_private_ip(hostname):
            raise SSRFBlockedError(
                message=f"Target '{hostname}' resolves to a private/reserved address.",
                details={"hostname": hostname},
            )
    except ValueError:
        # hostname is a domain name, not a raw IP — fall through.
        pass

    return True


def is_private_ip(hostname: str) -> bool:
    """Return ``True`` if *hostname* is a private, loopback, or reserved IP.

    Covers:
    * 10.0.0.0/8
    * 172.16.0.0/12
    * 192.168.0.0/16
    * 127.0.0.0/8  (loopback)
    * 169.254.0.0/16  (link-local)
    * ::1/128  (IPv6 loopback)
    * fc00::/7  (IPv6 unique-local)
    * fe80::/10  (IPv6 link-local)
    """
    try:
        addr = ipaddress.ip_address(hostname)
    except ValueError:
        return False
    return bool(
        addr.is_private
        or addr.is_loopback
        or addr.is_reserved
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_unspecified
    )


# ── Hashing ───────────────────────────────────────────────────────────────

def compute_file_hash(file_path: str | Path) -> str:
    """Return the SHA-256 hex digest of the file at *file_path*."""
    h = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


_INVISIBLE_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def compute_content_hash(text: str) -> str:
    """Return the SHA-256 hex digest of normalised *text*.

    Normalisation:
    * Strip invisible / control characters.
    * Replace consecutive whitespace with a single space.
    * Unify newlines to ``\\n``.
    * Strip leading / trailing whitespace.
    """
    cleaned = _INVISIBLE_RE.sub("", text)
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = cleaned.strip()
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()


# ── CSV injection ─────────────────────────────────────────────────────────

_CSV_INJECTION_RE = re.compile(r"^[=+\-\t\r@]")


def check_csv_injection(value: str) -> bool:
    """Return ``True`` if *value* starts with a potentially dangerous formula
    character (CSV injection check).

    Dangerous prefixes: ``=``, ``+``, ``-``, ``@``, tab, carriage-return.
    """
    return bool(_CSV_INJECTION_RE.match(value))
