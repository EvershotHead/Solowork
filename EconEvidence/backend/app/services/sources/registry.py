"""Source Registry service – CRUD, connectivity testing, and default source bootstrapping."""

from __future__ import annotations

import time

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import SourceNotFoundError, ValidationError
from app.core.ids import SOURCE_PREFIX, generate_id
from app.models.source import Source
from app.repositories.source_repository import SourceRepository
from app.services.sources.policies import SourcePolicyValidator
from app.services.sources.validators import SourceValidator


class SourceRegistry:
    """Central service for managing data sources."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.source_repo = SourceRepository(session)

    # ── Create ─────────────────────────────────────────────────────────────

    def create_source(self, **kwargs) -> Source:
        """Create a new source.

        Auto-generates ``source_id`` if not provided.
        Validates ``source_type``, ``acquisition_method``, ``access_level`` enums,
        and checks policy compliance.
        """
        # Auto-generate source_id
        if "source_id" not in kwargs:
            kwargs["source_id"] = generate_id(SOURCE_PREFIX)

        # Validate source_type
        source_type = kwargs.get("source_type")
        if source_type and not SourceValidator.validate_source_type(source_type):
            raise ValidationError(
                message=f"Invalid source_type: '{source_type}'",
                details={"source_type": source_type},
            )

        # Validate base_url
        base_url = kwargs.get("base_url")
        url_valid, url_error = SourceValidator.validate_base_url(base_url)
        if not url_valid:
            raise ValidationError(
                message=url_error,
                details={"base_url": base_url},
            )

        # Validate rate_limit
        rate_limit = kwargs.get("rate_limit_per_minute")
        rl_valid, rl_error = SourceValidator.validate_rate_limit(rate_limit)
        if not rl_valid:
            raise ValidationError(
                message=rl_error,
                details={"rate_limit_per_minute": rate_limit},
            )

        # Policy compliance check
        is_compliant, issues = SourcePolicyValidator.is_compliant(kwargs)
        if not is_compliant:
            raise ValidationError(
                message="Source policy validation failed",
                details={"issues": issues},
            )

        source = self.source_repo.create(**kwargs)
        return source

    # ── Read ───────────────────────────────────────────────────────────────

    def get_source(self, source_id: str) -> Source | None:
        """Get source by ``source_id``."""
        return self.source_repo.get_by_source_id(source_id)

    def list_sources(
        self,
        source_type: str | None = None,
        enabled: bool | None = None,
    ) -> list[Source]:
        """List sources with optional filters."""
        stmt = select(Source)

        if source_type is not None:
            stmt = stmt.where(Source.source_type == source_type)

        if enabled is not None:
            stmt = stmt.where(Source.enabled == enabled)

        return list(self.session.execute(stmt).scalars().all())

    # ── Update ─────────────────────────────────────────────────────────────

    def update_source(self, source_id: str, **kwargs) -> Source | None:
        """Update source fields."""
        source = self.source_repo.get_by_source_id(source_id)
        if source is None:
            return None

        # Validate source_type if being updated
        if "source_type" in kwargs and kwargs["source_type"] is not None:
            if not SourceValidator.validate_source_type(kwargs["source_type"]):
                raise ValidationError(
                    message=f"Invalid source_type: '{kwargs['source_type']}'",
                    details={"source_type": kwargs["source_type"]},
                )

        # Validate base_url if being updated
        if "base_url" in kwargs:
            url_valid, url_error = SourceValidator.validate_base_url(kwargs["base_url"])
            if not url_valid:
                raise ValidationError(
                    message=url_error,
                    details={"base_url": kwargs["base_url"]},
                )

        # Validate rate_limit if being updated
        if "rate_limit_per_minute" in kwargs:
            rl_valid, rl_error = SourceValidator.validate_rate_limit(
                kwargs["rate_limit_per_minute"]
            )
            if not rl_valid:
                raise ValidationError(
                    message=rl_error,
                    details={"rate_limit_per_minute": kwargs["rate_limit_per_minute"]},
                )

        # Policy compliance check on merged data
        merged = {
            "acquisition_method": kwargs.get("acquisition_method", source.acquisition_method),
            "access_level": kwargs.get("access_level", source.access_level),
            "fulltext_policy": kwargs.get("fulltext_policy", source.fulltext_policy),
            "redistribution_policy": kwargs.get(
                "redistribution_policy", source.redistribution_policy
            ),
        }
        is_compliant, issues = SourcePolicyValidator.is_compliant(merged)
        if not is_compliant:
            raise ValidationError(
                message="Source policy validation failed",
                details={"issues": issues},
            )

        for key, value in kwargs.items():
            if hasattr(source, key):
                setattr(source, key, value)

        self.session.flush()
        return source

    # ── Enable / Disable ───────────────────────────────────────────────────

    def enable_source(self, source_id: str) -> Source | None:
        """Enable a source."""
        source = self.source_repo.get_by_source_id(source_id)
        if source is None:
            return None
        source.enabled = True
        self.session.flush()
        return source

    def disable_source(self, source_id: str) -> Source | None:
        """Disable a source."""
        source = self.source_repo.get_by_source_id(source_id)
        if source is None:
            return None
        source.enabled = False
        self.session.flush()
        return source

    # ── Connectivity test ──────────────────────────────────────────────────

    def test_source(self, source_id: str) -> dict:
        """Test source connectivity.

        Returns a dict matching the ``SourceTestResult`` schema::

            {
                "source_id": "...",
                "accessible": bool,
                "status_code": int | None,
                "content_type": str | None,
                "latency_ms": int | None,
                "error": str | None,
                "enabled": bool
            }

        For URL-based sources a HEAD request is made to ``base_url``.
        For non-URL sources (``user_upload``, ``local_folder``) only the
        ``enabled`` flag is checked and ``accessible`` is always ``True``.
        """
        source = self.source_repo.get_by_source_id(source_id)
        if source is None:
            raise SourceNotFoundError(
                message=f"Source '{source_id}' not found",
                details={"source_id": source_id},
            )

        result: dict = {
            "source_id": source_id,
            "accessible": False,
            "status_code": None,
            "content_type": None,
            "latency_ms": None,
            "error": None,
            "enabled": source.enabled,
        }

        # Non-URL sources: just check enabled status
        if not source.base_url:
            result["accessible"] = True
            return result

        # URL-based sources: make a HEAD request
        try:
            start = time.monotonic()
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                response = client.head(source.base_url)
            elapsed_ms = int((time.monotonic() - start) * 1000)

            result["status_code"] = response.status_code
            result["content_type"] = response.headers.get("content-type")
            result["latency_ms"] = elapsed_ms
            result["accessible"] = 200 <= response.status_code < 400

        except httpx.TimeoutException:
            result["error"] = "Request timed out"
        except httpx.ConnectError:
            result["error"] = "Connection failed"
        except Exception as exc:
            result["error"] = str(exc)

        return result

    # ── Default sources ────────────────────────────────────────────────────

    def initialize_default_sources(self) -> list[Source]:
        """Create built-in default sources if they don't exist.

        Default sources:
        - User Upload
        - Manual URL Import
        - Sample Policy Source
        - Sample Corporate Source
        - Sample Academic Source
        """
        defaults: list[dict] = [
            {
                "source_id": "src_default_upload",
                "name": "user_upload",
                "display_name": "User Upload",
                "source_type": "user_upload",
                "base_url": None,
                "description": "用户手动上传文件",
                "acquisition_method": "manual_upload",
                "access_level": "private",
                "fulltext_policy": "available",
                "redistribution_policy": "no_redistribution",
                "enabled": True,
            },
            {
                "source_id": "src_default_url_import",
                "name": "manual_url_import",
                "display_name": "Manual URL Import",
                "source_type": "other",
                "base_url": None,
                "description": "用户手动输入URL导入",
                "acquisition_method": "url_import",
                "access_level": "public",
                "fulltext_policy": "partial",
                "redistribution_policy": "attribution_required",
                "enabled": True,
            },
            {
                "source_id": "src_sample_gov",
                "name": "sample_policy_source",
                "display_name": "Sample Policy Source",
                "source_type": "government",
                "base_url": None,
                "description": "示例政策文件数据源",
                "acquisition_method": "sample",
                "access_level": "public",
                "fulltext_policy": "available",
                "redistribution_policy": "open",
                "enabled": True,
            },
            {
                "source_id": "src_sample_corp",
                "name": "sample_corporate_source",
                "display_name": "Sample Corporate Source",
                "source_type": "company",
                "base_url": None,
                "description": "示例企业报告数据源",
                "acquisition_method": "sample",
                "access_level": "public",
                "fulltext_policy": "partial",
                "redistribution_policy": "attribution_required",
                "enabled": True,
            },
            {
                "source_id": "src_sample_academic",
                "name": "sample_academic_source",
                "display_name": "Sample Academic Source",
                "source_type": "academic",
                "base_url": None,
                "description": "示例学术论文数据源",
                "acquisition_method": "sample",
                "access_level": "open_access",
                "fulltext_policy": "available",
                "redistribution_policy": "open",
                "enabled": True,
            },
        ]

        created: list[Source] = []
        for data in defaults:
            existing = self.source_repo.get_by_source_id(data["source_id"])
            if existing is None:
                source = self.source_repo.create(**data)
                created.append(source)

        return created
