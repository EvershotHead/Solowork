"""API v1 router – aggregates all v1 endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    dashboard,
    documents,
    entities,
    evidence,
    health,
    ingestion,
    policies,
    policy_sources,
    policy_sync,
    search,
    settings,
    sources,
)

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(sources.router, prefix="/sources", tags=["sources"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(evidence.router, prefix="/evidence", tags=["evidence"])
api_router.include_router(entities.router, prefix="/entities", tags=["entities"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(policies.router, prefix="/policies", tags=["policies"])
api_router.include_router(policy_sources.router, prefix="/policy-sources", tags=["policy-sources"])
api_router.include_router(policy_sync.router, prefix="/policy-sync", tags=["policy-sync"])
