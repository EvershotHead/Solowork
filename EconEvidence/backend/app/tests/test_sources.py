"""Test Source operations – CRUD, validation, and compliance."""

import pytest

from app.core.exceptions import ValidationError
from app.models.source import Source
from app.services.sources.registry import SourceRegistry
from app.services.sources.validators import SourceValidator
from app.services.sources.policies import SourcePolicyValidator


class TestSourceCRUD:
    """Test Source create, read, update, disable operations."""

    def test_create_source(self, session, sample_source_data):
        registry = SourceRegistry(session=session)
        source = registry.create_source(**sample_source_data)
        session.flush()

        assert source.source_id == "src_test001"
        assert source.name == "test_source"
        assert source.display_name == "测试来源"
        assert source.source_type == "user_upload"
        assert source.enabled is True

    def test_get_source(self, session, sample_source_data):
        registry = SourceRegistry(session=session)
        registry.create_source(**sample_source_data)
        session.flush()

        found = registry.get_source("src_test001")
        assert found is not None
        assert found.name == "test_source"

    def test_update_source(self, session, sample_source_data):
        registry = SourceRegistry(session=session)
        registry.create_source(**sample_source_data)
        session.flush()

        updated = registry.update_source(
            "src_test001",
            display_name="更新后的名称",
            description="新的描述",
        )
        assert updated is not None
        assert updated.display_name == "更新后的名称"
        assert updated.description == "新的描述"

    def test_disable_source(self, session, sample_source_data):
        registry = SourceRegistry(session=session)
        registry.create_source(**sample_source_data)
        session.flush()

        disabled = registry.disable_source("src_test001")
        assert disabled is not None
        assert disabled.enabled is False

        # Re-enable
        enabled = registry.enable_source("src_test001")
        assert enabled is not None
        assert enabled.enabled is True


class TestSourceValidation:
    """Test source type and field validation."""

    def test_invalid_source_type(self, session, sample_source_data):
        registry = SourceRegistry(session=session)
        sample_source_data["source_type"] = "invalid_type"

        with pytest.raises(ValidationError) as exc_info:
            registry.create_source(**sample_source_data)

        assert "Invalid source_type" in exc_info.value.message

    def test_source_compliance_validation(self):
        # Test compliant data
        compliant_data = {
            "acquisition_method": "manual_upload",
            "access_level": "public",
            "fulltext_policy": "available",
            "redistribution_policy": "open",
        }
        is_compliant, issues = SourcePolicyValidator.is_compliant(compliant_data)
        assert is_compliant is True
        assert len(issues) == 0

        # Test forbidden acquisition method
        forbidden_data = {
            "acquisition_method": "bypass_paywall",
            "access_level": "public",
            "fulltext_policy": "available",
        }
        is_compliant, issues = SourcePolicyValidator.is_compliant(forbidden_data)
        assert is_compliant is False
        assert any("forbidden" in issue.lower() for issue in issues)

        # Test missing required fields
        missing_data = {}
        is_compliant, issues = SourcePolicyValidator.is_compliant(missing_data)
        assert is_compliant is False
        assert len(issues) > 0

    def test_valid_source_types(self):
        valid_types = [
            "government", "academic", "news", "company",
            "ngo", "international_org", "other", "user_upload",
        ]
        for t in valid_types:
            assert SourceValidator.validate_source_type(t) is True

        assert SourceValidator.validate_source_type("invalid") is False

    def test_invalid_base_url(self):
        # localhost should be rejected
        valid, error = SourceValidator.validate_base_url("http://localhost:8080/api")
        assert valid is False
        assert error is not None

        # Private IP should be rejected
        valid, error = SourceValidator.validate_base_url("http://192.168.1.1/api")
        assert valid is False

        # ftp scheme should be rejected
        valid, error = SourceValidator.validate_base_url("ftp://example.com/data")
        assert valid is False

        # Valid URL should pass
        valid, error = SourceValidator.validate_base_url("https://example.com/api")
        assert valid is True
        assert error is None

        # None URL should pass (non-URL sources)
        valid, error = SourceValidator.validate_base_url(None)
        assert valid is True
