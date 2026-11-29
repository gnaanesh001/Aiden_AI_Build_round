"""Structured JSON logging with request-ID propagation.

Every log line is a single JSON object for easy parsing by log aggregators.
Request IDs are injected via a contextvar set by the FastAPI middleware.
"""

from __future__ import annotations

import json
import logging
import sys
import uuid
from contextvars import ContextVar

# Contextvar holds the current request's correlation ID
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class JSONFormatter(logging.Formatter):
    """Emit log records as single-line JSON for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(""),
        }
        if record.exc_info and record.exc_info[0] is not None:
            log_entry["exception"] = self.formatException(record.exc_info)
        # Merge well-known extra fields for observability
        for key in (
            "duration_ms",
            "dataset_id",
            "rows",
            "cache_status",
            "llm_model",
            "llm_latency_ms",
            "tokens_in",
            "tokens_out",
        ):
            val = getattr(record, key, None)
            if val is not None:
                log_entry[key] = val
        return json.dumps(log_entry, default=str)


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger with JSON structured output to stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    # Suppress noisy third-party loggers
    for name in ("uvicorn.access", "httpx", "httpcore", "google"):
        logging.getLogger(name).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced application logger."""
    return logging.getLogger(f"communityconnect.{name}")


def generate_request_id() -> str:
    """Generate a short unique request ID (12 hex chars)."""
    return uuid.uuid4().hex[:12]
