"""Pytest fixtures for EconEvidence backend tests."""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base


@pytest.fixture(scope="session")
def engine():
    """Create in-memory SQLite engine for testing."""
    engine = create_engine("sqlite:///:memory:")

    # Enable foreign key support in SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def session(engine):
    """Create a new database session for each test."""
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def sample_source_data():
    return {
        "source_id": "src_test001",
        "name": "test_source",
        "display_name": "测试来源",
        "source_type": "user_upload",
        "acquisition_method": "manual_upload",
        "access_level": "public",
        "fulltext_policy": "available",
        "redistribution_policy": "open",
        "enabled": True,
    }


@pytest.fixture
def sample_document_data():
    return {
        "document_id": "doc_test001",
        "source_id": "src_test001",
        "canonical_title": "测试文档",
        "document_type": "policy",
        "language": "zh",
        "processing_status": "pending",
        "content_status": "metadata_only",
    }
