"""Structured logs: JSON lines on stdout with the request id and no personal data.

Every record becomes one JSON object (`ts`, `level`, `logger`, `msg`, `request_id`, and the
access fields when present). Exceptions attached to a record are rendered by
`describe_failure` (types, SQLSTATE, frames), never by their message, which can echo user
input. uvicorn's own loggers go through the same handler; its access log is switched off
because it prints the client address and the query string (the API writes its own).
"""

import json
import logging
import sys
from contextvars import ContextVar
from typing import Any

from app.core import clock
from app.core.errors import describe_failure
from app.core.settings import Settings

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Extra record attributes the formatter copies; everything else on a record is dropped.
ACCESS_FIELDS = ("method", "route", "status", "duration_ms")
# HTTP client libraries log each request's full URL (query string included) at INFO.
OUTBOUND_HTTP_LOGGERS = ("httpx", "httpx2", "httpcore")


def current_request_id() -> str | None:
    """The id of the request being handled, or None outside a request."""
    return request_id_var.get()


class JsonFormatter(logging.Formatter):
    """One JSON object per record; exception text comes only from `describe_failure`."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "ts": clock.now().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
        }
        for field in ACCESS_FIELDS:
            if hasattr(record, field):
                entry[field] = getattr(record, field)
        if record.exc_info and record.exc_info[1] is not None:
            entry["error"] = describe_failure(record.exc_info[1])
        return json.dumps(entry, ensure_ascii=False)


class _RequestIdFilter(logging.Filter):
    """Stamp each record with the id of the request it was emitted in."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


class _StdoutHandler(logging.StreamHandler):  # type: ignore[type-arg]
    """Writes to the current `sys.stdout`, so redirected or captured output is followed."""

    def emit(self, record: logging.LogRecord) -> None:
        self.setStream(sys.stdout)
        super().emit(record)


def configure_logging(settings: Settings) -> None:
    """Install the JSON handler on the root logger (once) and quiet uvicorn's own output.

    Other handlers on the root logger (pytest's capture) are left in place.
    """
    root = logging.getLogger()
    for handler in [h for h in root.handlers if isinstance(h, _StdoutHandler)]:
        root.removeHandler(handler)
    handler = _StdoutHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(_RequestIdFilter())
    root.addHandler(handler)
    root.setLevel(settings.log_level)
    for name in ("uvicorn", "uvicorn.error"):
        server_logger = logging.getLogger(name)
        server_logger.handlers.clear()
        server_logger.propagate = True
    for name in OUTBOUND_HTTP_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    access = logging.getLogger("uvicorn.access")
    access.handlers.clear()
    access.propagate = False
    access.disabled = True
