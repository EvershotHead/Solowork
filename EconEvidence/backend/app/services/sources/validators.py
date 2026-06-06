"""Source validators – URL, type, and rate-limit validation."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlparse


class SourceValidator:
    """Validate source fields before persistence."""

    # Enum values matching the Source model conventions.
    VALID_SOURCE_TYPES: list[str] = [
        "government",
        "academic",
        "news",
        "company",
        "ngo",
        "international_org",
        "other",
        "user_upload",
    ]

    @staticmethod
    def validate_base_url(url: str | None) -> tuple[bool, str | None]:
        """Validate base URL format.

        - Must be http or https
        - Must have a valid hostname
        - No localhost or private IPs

        Returns ``(is_valid, error_message)``.
        """
        if url is None:
            return True, None

        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return False, f"URL scheme must be http or https, got '{parsed.scheme}'"

        hostname = parsed.hostname
        if not hostname:
            return False, "URL must have a valid hostname"

        # Block localhost variants
        if hostname in ("localhost", "127.0.0.1", "::1"):
            return False, "localhost URLs are not allowed"

        # Block private / reserved IP ranges
        try:
            ip = ipaddress.ip_address(hostname)
            if ip.is_private or ip.is_reserved or ip.is_loopback:
                return False, "Private or reserved IP addresses are not allowed"
        except ValueError:
            # hostname is a domain name, not an IP – that's fine
            pass

        return True, None

    @staticmethod
    def validate_source_type(source_type: str) -> bool:
        """Validate ``source_type`` enum value."""
        return source_type in SourceValidator.VALID_SOURCE_TYPES

    @staticmethod
    def validate_rate_limit(rate_limit: int | None) -> tuple[bool, str | None]:
        """Validate rate limit is reasonable (1–1000).

        Returns ``(is_valid, error_message)``.
        """
        if rate_limit is None:
            return True, None

        if not isinstance(rate_limit, int):
            return False, "Rate limit must be an integer"

        if rate_limit < 1:
            return False, "Rate limit must be at least 1"

        if rate_limit > 1000:
            return False, "Rate limit must not exceed 1000"

        return True, None
