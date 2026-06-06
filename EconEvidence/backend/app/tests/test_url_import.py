"""Test URL import security – SSRF protection, private IP blocking, protocol filtering."""

import pytest

from app.core.exceptions import UrlNotAllowedError, SSRFBlockedError
from app.core.security import is_url_allowed


class TestURLImportSecurity:
    """Test URL validation and SSRF protection."""

    def test_localhost_blocked(self):
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://localhost:8080/api")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://127.0.0.1/api")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://0.0.0.0/")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://[::1]/")

    def test_private_ip_blocked(self):
        # 192.168.x.x
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://192.168.1.1/")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://192.168.0.100/api")

        # 10.x.x.x
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://10.0.0.1/")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://10.255.255.255/data")

        # 172.16.x.x - 172.31.x.x
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://172.16.0.1/")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://172.31.255.255/")

    def test_file_protocol_blocked(self):
        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("file:///etc/passwd")

        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("ftp://example.com/file")

        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("data:text/html,<script>alert(1)</script>")

        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("javascript:alert(1)")

    def test_https_allowed(self):
        assert is_url_allowed("https://example.com") is True
        assert is_url_allowed("https://example.com/path/to/resource") is True
        assert is_url_allowed("http://example.com") is True

    def test_url_validation_function(self):
        # Test various URL patterns

        # Valid public URLs
        assert is_url_allowed("https://www.example.com/api/v1/data") is True
        assert is_url_allowed("http://api.example.com/endpoint") is True

        # Loopback addresses
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://localhost/")

        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://127.0.0.1:3000/")

        # Link-local addresses
        with pytest.raises(SSRFBlockedError):
            is_url_allowed("http://169.254.169.254/latest/meta-data/")

        # Blocked schemes
        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("file:///etc/shadow")

        with pytest.raises(UrlNotAllowedError):
            is_url_allowed("ftp://internal.server/data")
