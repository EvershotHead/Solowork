"""Source policy validator – compliance checks for acquisition methods and policies."""

from __future__ import annotations


class SourcePolicyValidator:
    """Validate source policies for compliance."""

    ALLOWED_ACQUISITION_METHODS: list[str] = [
        "public_api",
        "public_web",
        "rss",
        "sitemap",
        "manual_upload",
        "url_import",
        "licensed_api",
        "local_import",
        "sample",
    ]

    FORBIDDEN_METHODS: list[str] = [
        "bypass_paywall",
        "bypass_captcha",
        "auto_login",
        "scrape_restricted",
        "unauthorized_download",
    ]

    VALID_ACCESS_LEVELS: list[str] = [
        "public",
        "open_access",
        "restricted",
        "private",
        "licensed",
    ]

    VALID_FULLTEXT_POLICIES: list[str] = [
        "available",
        "partial",
        "unavailable",
        "link_only",
    ]

    VALID_REDISTRIBUTION_POLICIES: list[str] = [
        "open",
        "attribution_required",
        "non_commercial",
        "no_redistribution",
        "unknown",
    ]

    @staticmethod
    def validate_acquisition_method(method: str) -> bool:
        """Check if acquisition method is allowed and not forbidden."""
        if method in SourcePolicyValidator.FORBIDDEN_METHODS:
            return False
        return method in SourcePolicyValidator.ALLOWED_ACQUISITION_METHODS

    @staticmethod
    def validate_access_level(level: str) -> bool:
        """Check if access level is valid."""
        return level in SourcePolicyValidator.VALID_ACCESS_LEVELS

    @staticmethod
    def validate_fulltext_policy(policy: str) -> bool:
        """Check if fulltext policy is valid."""
        return policy in SourcePolicyValidator.VALID_FULLTEXT_POLICIES

    @staticmethod
    def validate_redistribution_policy(policy: str) -> bool:
        """Check if redistribution policy is valid."""
        return policy in SourcePolicyValidator.VALID_REDISTRIBUTION_POLICIES

    @staticmethod
    def is_compliant(source_data: dict) -> tuple[bool, list[str]]:
        """Check if source data is compliant.

        Returns ``(is_compliant, list_of_issues)``.
        """
        issues: list[str] = []

        # Check acquisition method
        method = source_data.get("acquisition_method")
        if method:
            if method in SourcePolicyValidator.FORBIDDEN_METHODS:
                issues.append(
                    f"Acquisition method '{method}' is forbidden – "
                    "bypassing access restrictions is not allowed"
                )
            elif method not in SourcePolicyValidator.ALLOWED_ACQUISITION_METHODS:
                issues.append(
                    f"Acquisition method '{method}' is not in the allowed list"
                )
        else:
            issues.append("acquisition_method is required")

        # Check access level
        access_level = source_data.get("access_level")
        if access_level:
            if not SourcePolicyValidator.validate_access_level(access_level):
                issues.append(f"Access level '{access_level}' is not valid")
        else:
            issues.append("access_level is required")

        # Check fulltext policy
        fulltext_policy = source_data.get("fulltext_policy")
        if fulltext_policy:
            if not SourcePolicyValidator.validate_fulltext_policy(fulltext_policy):
                issues.append(f"Fulltext policy '{fulltext_policy}' is not valid")
        else:
            issues.append("fulltext_policy is required")

        # Check redistribution policy (optional but if provided must be valid)
        redistribution_policy = source_data.get("redistribution_policy")
        if redistribution_policy and not SourcePolicyValidator.validate_redistribution_policy(
            redistribution_policy
        ):
            issues.append(
                f"Redistribution policy '{redistribution_policy}' is not valid"
            )

        return len(issues) == 0, issues

    @staticmethod
    def get_compliance_notice() -> str:
        """Return compliance notice text for UI display."""
        return (
            "EconEvidence 仅处理公开资料、开放获取资料和用户有权访问的材料。"
            "请勿配置绕过登录、付费墙或访问限制的采集方式。"
        )
