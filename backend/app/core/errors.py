"""The error envelope: every failure reaches the client as `{code, message, fields}`.

Messages are short generic English sentences; the frontend localizes by `code` and by the
`fields` reasons. Internals (exception text, stack traces) never reach a response.
"""

import logging
import traceback
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.exc import DBAPIError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("tadrij.errors")

INTERNAL_ERROR_MESSAGE = "Something went wrong."


class ApiErrorBody(BaseModel):
    """The JSON body of every error response."""

    code: str
    message: str
    fields: dict[str, str] = Field(default_factory=dict)


class ApiError(Exception):
    """An expected failure raised by a router or service, rendered as the envelope."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: Mapping[str, str] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = dict(fields or {})
        self.headers = dict(headers or {})


def error_response(
    status: int,
    code: str,
    message: str,
    fields: Mapping[str, str] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Build an envelope response (also used by middleware that cannot raise)."""
    body = ApiErrorBody(code=code, message=message, fields=dict(fields or {}))
    return JSONResponse(status_code=status, content=body.model_dump(), headers=headers)


# HTTP errors Starlette raises itself (routing, later auth and limits): status -> (code, message).
_HTTP_ERRORS: dict[int, tuple[str, str]] = {
    401: ("unauthenticated", "Sign in to continue."),
    403: ("forbidden", "You do not have access to this."),
    404: ("not_found", "Not found."),
    405: ("method_not_allowed", "Method not allowed."),
    413: ("payload_too_large", "The request is too large."),
    429: ("rate_limited", "Too many requests. Try again later."),
    503: ("service_unavailable", "The service is temporarily unavailable."),
}

# Pydantic error types -> the validation reasons the spec lists.
_REASONS: dict[str, str] = {
    "missing": "missing",
    "string_too_short": "too_short",
    "too_short": "too_short",
    "string_too_long": "too_long",
    "too_long": "too_long",
    "greater_than": "out_of_range",
    "greater_than_equal": "out_of_range",
    "less_than": "out_of_range",
    "less_than_equal": "out_of_range",
    "literal_error": "invalid_choice",
    "enum": "invalid_choice",
    "invalid_url": "invalid_url",
    "url_parsing": "invalid_url",
    "url_scheme": "invalid_url",
}
_FORMAT_SUFFIXES = ("_parsing", "_type", "_pattern_mismatch", "_from_datetime_inexact")
_LOCATIONS = frozenset({"body", "query", "path", "header", "cookie"})


def _reason(error_type: str) -> str:
    if error_type in _REASONS:
        return _REASONS[error_type]
    if error_type.endswith(_FORMAT_SUFFIXES) or error_type in {"json_invalid", "uuid_version"}:
        return "invalid_format"
    return "invalid"


def _field_name(location: Sequence[int | str]) -> str:
    """Dotted location without the `body`/`query`/`path` prefix (`profile.name`, `items.0`)."""
    parts = [str(part) for part in location]
    if len(parts) > 1 and parts[0] in _LOCATIONS:
        parts = parts[1:]
    return ".".join(parts)


async def _on_api_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    return error_response(exc.status, exc.code, exc.message, exc.fields, exc.headers)


def validation_fields(errors: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """`{dotted field: reason}` from pydantic's `errors()`: the `fields` of a 422 envelope."""
    fields: dict[str, str] = {}
    for error in errors:
        # Malformed JSON is located at ("body", <character offset>): name the body, not the offset.
        location = error["loc"][:1] if error["type"] == "json_invalid" else error["loc"]
        fields.setdefault(_field_name(location), _reason(str(error["type"])))
    return fields


async def _on_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    fields = validation_fields(exc.errors())
    return error_response(422, "validation_error", "Some fields are invalid.", fields)


async def _on_http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code, message = _HTTP_ERRORS.get(exc.status_code, ("http_error", "The request failed."))
    return error_response(exc.status_code, code, message, headers=exc.headers)


def describe_failure(exc: BaseException) -> str:
    """A log line for an unexpected failure that carries no personal data.

    Exception messages are left out: a database error's text echoes bound values (an email in
    `invalid input syntax ... "lina@example.org"`), and engines hide parameters only from the
    `[parameters]` part. What remains is each exception's type, a database error's SQLSTATE
    and SQL text (placeholders only), and the stack frames.
    """
    lines: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        lines.append(_describe_one(current))
        lines.extend(line.rstrip() for line in traceback.format_tb(current.__traceback__))
        current = current.__cause__ or current.__context__
    return "\n".join(lines)


def _describe_one(exc: BaseException) -> str:
    name = f"{type(exc).__module__}.{type(exc).__qualname__}"
    if not isinstance(exc, DBAPIError):
        return name
    sqlstate = getattr(exc.orig, "sqlstate", None)
    return f"{name} sqlstate={sqlstate} sql={exc.statement!r}"


async def _on_database_unavailable(_: Request, exc: Exception) -> JSONResponse:
    logger.error("database unavailable: %s", describe_failure(exc))
    code, message = _HTTP_ERRORS[503]
    return error_response(503, code, message)


async def _on_unhandled(_: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled error: %s", describe_failure(exc))
    return error_response(500, "internal_error", INTERNAL_ERROR_MESSAGE)


class UnhandledErrorMiddleware:
    """Turn an unhandled exception from the layers inside it into the 500 envelope.

    Starlette would hand it to its outermost error middleware, which skips the other
    middleware (no security headers, no request id) and re-raises to the server, whose log
    line carries the exception message. Here it is logged once, without the message, and
    the response passes back through every middleware.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        response_started = False

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            response_started = response_started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception as exc:
            logger.error("unhandled error: %s", describe_failure(exc))
            if not response_started:
                await error_response(500, "internal_error", INTERNAL_ERROR_MESSAGE)(
                    scope, receive, send
                )


def install_error_handlers(app: FastAPI) -> None:
    """Route every kind of failure through the envelope."""
    app.add_exception_handler(ApiError, _on_api_error)
    app.add_exception_handler(RequestValidationError, _on_validation_error)
    app.add_exception_handler(StarletteHTTPException, _on_http_error)
    app.add_exception_handler(OperationalError, _on_database_unavailable)
    app.add_exception_handler(Exception, _on_unhandled)
