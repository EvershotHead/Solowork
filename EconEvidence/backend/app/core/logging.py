"""JSON structured logging configuration."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

# Keys whose values should never appear in full in log output.
_SENSITIVE_KEYS = frozenset({"password", "secret", "token", "api_key", "authorization"})
# Maximum length for any single string value in the log payload.
_MAX_VALUE_LENGTH = 256


class _JsonFormatter(logging.Formatter):
    """Emit each log record as a single JSON line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Attach request_id if it was bound to the record.
        request_id = getattr(record, "request_id", None)
        if request_id:
            payload["request_id"] = request_id

        # Merge structured extra fields (skip internal attrs).
        reserved = {
            "name", "msg", "args", "created", "relativeCreated",
            "exc_info", "exc_text", "stack_info", "lineno", "funcName",
            "pathname", "filename", "module", "thread", "threadName",
            "process", "processName", "levelname", "levelno", "message",
            "msecs", "taskName",
        }
        for key, value in record.__dict__.items():
            if key not in reserved and key not in payload:
                payload[key] = _sanitize(key, value)

        if record.exc_info and record.exc_info[1] is not None:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str, ensure_ascii=False)


class _HumanFormatter(logging.Formatter):
    """Human-readable formatter for local development."""

    def format(self, record: logging.LogRecord) -> str:
        request_id = getattr(record, "request_id", None)
        rid = f" [{request_id}]" if request_id else ""
        base = (
            f"{datetime.now(tz=timezone.utc).isoformat()} "
            f"{record.levelname: <8} "
            f"{record.name}{rid} "
            f"{record.getMessage()}"
        )
        if record.exc_info and record.exc_info[1] is not None:
            base += "\n" + self.formatException(record.exc_info)
        return base


def _sanitize(key: str, value: Any) -> Any:
    """Redact sensitive keys and truncate overly long string values."""
    if isinstance(value, str):
        if key.lower() in _SENSITIVE_KEYS:
            return "***REDACTED***"
        if len(value) > _MAX_VALUE_LENGTH:
            return value[:_MAX_VALUE_LENGTH] + "...[truncated]"
    return value


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configure the root logger.

    Parameters
    ----------
    log_level:
        One of ``DEBUG``, ``INFO``, ``WARNING``, ``ERROR``, ``CRITICAL``.
    log_format:
        ``"json"`` for structured JSON output, anything else for
        human-readable output.
    """
    root = logging.getLogger()
    root.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Remove existing handlers to avoid duplicates on re-init.
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    if log_format == "json":
        handler.setFormatter(_JsonFormatter())
    else:
        handler.setFormatter(_HumanFormatter())

    root.addHandler(handler)

    # Quiet down noisy third-party loggers.
    for name in ("uvicorn.access", "sqlalchemy.engine"):
        logging.getLogger(name).setLevel(logging.WARNING)
