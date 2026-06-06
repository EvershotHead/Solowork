"""Test API endpoints using FastAPI TestClient."""

import pytest
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.main import app
from app.core.config import Settings


def _get_test_settings(tmp_path):
    return Settings(
        STORAGE_ROOT=str(tmp_path / "storage"),
        DATABASE_URL="sqlite:///:memory:",
    )


@pytest.fixture
def client(tmp_path):
    """Create a TestClient with database dependency override.

    Uses StaticPool so the same SQLite connection is shared across threads,
    avoiding 'SQLite objects created in a thread can only be used in that
    same thread' errors when FastAPI runs endpoints in a thread pool.
    """
    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    from app.core.database import get_db
    app.dependency_overrides[get_db] = override_get_db

    test_settings = _get_test_settings(tmp_path)
    from app.dependencies import get_settings
    app.dependency_overrides[get_settings] = lambda: test_settings

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


class TestHealthEndpoints:
    """Test health and readiness endpoints."""

    def test_health_endpoint(self, client):
        response = client.get("/api/v1/health/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "0.1.0"
        assert "timestamp" in data

    def test_readiness_endpoint(self, client):
        response = client.get("/api/v1/health/readiness")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "storage" in data


class TestSourceEndpoints:
    """Test source CRUD endpoints."""

    def test_list_sources(self, client):
        response = client.get("/api/v1/sources")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_create_source(self, client):
        payload = {
            "name": "test_api_source",
            "source_type": "user_upload",
            "acquisition_method": "manual_upload",
            "access_level": "public",
            "fulltext_policy": "available",
            "redistribution_policy": "open",
        }
        response = client.post("/api/v1/sources", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "test_api_source"
        assert data["source_type"] == "user_upload"
        assert "source_id" in data


class TestDocumentEndpoints:
    """Test document listing endpoint."""

    def test_list_documents(self, client):
        response = client.get("/api/v1/documents")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "items" in data


class TestSearchEndpoint:
    """Test search endpoint."""

    def test_search_endpoint(self, client):
        payload = {
            "query": "经济政策",
            "mode": "keyword",
        }
        response = client.post("/api/v1/search", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "mode" in data
        assert "results" in data
        assert data["query"] == "经济政策"


class TestEntityEndpoints:
    """Test entity listing endpoint."""

    def test_list_entities(self, client):
        response = client.get("/api/v1/entities")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "items" in data
