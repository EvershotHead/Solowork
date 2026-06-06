"""FastAPI application entry-point."""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import AppException, InternalError, error_response
from app.core.logging import setup_logging

logger = logging.getLogger(__name__)

# ── Request-ID context ────────────────────────────────────────────────────

_request_id_ctx: str | None = None


def get_request_id() -> str | None:
    """Return the request ID for the current async context (if set)."""
    return _request_id_ctx


# ── Lifespan ──────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: configure logging and signal startup/shutdown."""
    settings = get_settings()
    setup_logging(log_level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
    logger.info("EconEvidence starting up  env=%s", settings.APP_ENV)
    yield
    logger.info("EconEvidence shutting down")


# ── App factory ───────────────────────────────────────────────────────────

settings = get_settings()

app = FastAPI(
    title="EconEvidence",
    version="0.1.0",
    description="Economic Policy & Business Evidence Research Platform",
    lifespan=lifespan,
)


# ── CORS ──────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request-ID middleware ─────────────────────────────────────────────────

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a unique ``request_id`` to every request and bind it to log records."""
    global _request_id_ctx
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    _request_id_ctx = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ── Exception handlers ────────────────────────────────────────────────────

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Return a standardised JSON error for all :class:`AppException` subclasses."""
    request_id = getattr(request.state, "request_id", None) or request.headers.get(
        "X-Request-ID"
    )
    payload = error_response(exc, request_id=str(request_id) if request_id else None)
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler that wraps unexpected exceptions as 500 errors."""
    logger.exception("Unhandled exception: %s", exc)
    request_id = request.headers.get("X-Request-ID")
    internal = InternalError(message="An unexpected error occurred")
    payload = error_response(internal, request_id=request_id)
    return JSONResponse(status_code=500, content=payload)


# ── API router ────────────────────────────────────────────────────────────

from app.api.v1.router import api_router as v1_router  # noqa: E402

app.include_router(v1_router, prefix=settings.API_V1_PREFIX)
