"""Request body size limit (`MAX_REQUEST_BYTES`, CLAUDE.md "request size limits").

A declared `Content-Length` over the limit is refused before the body is read. A body without
one (chunked) is counted while it streams and cut off at the limit; the 413 raised from
`receive` reaches the client through the error handlers as `payload_too_large`.
"""

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response

TOO_LARGE_MESSAGE = "The request is too large."


def _declared_length(scope: Scope) -> int | None:
    """The `Content-Length` header as a number, None when absent or not a number."""
    value = Headers(scope=scope).get("content-length")
    return int(value) if value is not None and value.isdigit() else None


class RequestSizeMiddleware:
    """Refuse request bodies larger than `max_bytes` with 413 `payload_too_large`."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = _declared_length(scope)
        if declared is not None and declared > self.max_bytes:
            response = error_response(413, "payload_too_large", TOO_LARGE_MESSAGE)
            await response(scope, receive, send)
            return
        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise HTTPException(413)
            return message

        await self.app(scope, counting_receive, send)
