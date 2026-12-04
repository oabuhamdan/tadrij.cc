"""Request id and access log (outermost middleware, spec feature 2 "Request id and logs").

A well-formed incoming `X-Request-ID` is kept so a trace can cross the proxy; anything else
is replaced by a fresh UUID4. The id is echoed on every response and stamped on every log
record of the request. The access line names the route template, never the raw path or the
query string, which can carry personal data.
"""

import logging
import re
import time
import uuid

from fastapi.routing import APIRoute
from starlette.datastructures import Headers, MutableHeaders
from starlette.routing import Route
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logs import request_id_var

REQUEST_ID_HEADER = "X-Request-ID"
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9-]{8,64}")

access_logger = logging.getLogger("tadrij.access")


def _incoming_request_id(scope: Scope) -> str:
    """The client's id when it is 8 to 64 letters, digits or dashes, else a new UUID4."""
    candidate = Headers(scope=scope).get("x-request-id", "")
    return candidate if _VALID_REQUEST_ID.fullmatch(candidate) else str(uuid.uuid4())


def _route_template(scope: Scope, api_prefix: str) -> str | None:
    """The matched route's path template (`/api/paths/{path_id}`), or None when unmatched.

    FastAPI includes feature routers lazily, so an API route's own path lacks the `/api`
    prefix the app factory mounts it under.
    """
    route = scope.get("route")
    if not isinstance(route, Route):
        return None
    return f"{api_prefix}{route.path}" if isinstance(route, APIRoute) else route.path


class RequestIdMiddleware:
    """Assign the request id, echo it, and write one access line per request."""

    def __init__(self, app: ASGIApp, api_prefix: str) -> None:
        self.app = app
        self.api_prefix = api_prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = _incoming_request_id(scope)
        token = request_id_var.set(request_id)
        started = time.monotonic()
        status = 500

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            access_logger.info(
                "request finished",
                extra={
                    "method": scope["method"],
                    "route": _route_template(scope, self.api_prefix),
                    "status": status,
                    "duration_ms": round((time.monotonic() - started) * 1000, 1),
                },
            )
            request_id_var.reset(token)
