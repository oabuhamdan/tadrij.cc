"""CORS for the configured origins only (README.md "CORS limited to configured origins").

Written here rather than taken from Starlette because Starlette's middleware sends
`Access-Control-Allow-Credentials` to any origin and answers a refused preflight in plain
text; here an unlisted origin gets no CORS header at all and errors use the envelope.
"""

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response

ALLOWED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
ALLOWED_HEADERS = ("Content-Type", "X-CSRF-Token", "X-Request-ID")
PREFLIGHT_MAX_AGE_SECONDS = 600


class CorsMiddleware:
    """Answer preflights and mark responses readable for the origins in `CORS_ORIGINS`."""

    def __init__(self, app: ASGIApp, origins: tuple[str, ...]) -> None:
        self.app = app
        self.origins = frozenset(origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_headers = Headers(scope=scope)
        origin = request_headers.get("origin")
        if origin is None:
            await self.app(scope, receive, send)
            return
        is_preflight = (
            scope["method"] == "OPTIONS" and "access-control-request-method" in request_headers
        )
        allowed = origin in self.origins
        if is_preflight:
            await self._preflight(origin, allowed)(scope, receive, send)
            return

        async def send_with_cors(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.add_vary_header("Origin")
                if allowed:
                    headers["Access-Control-Allow-Origin"] = origin
                    headers["Access-Control-Allow-Credentials"] = "true"
            await send(message)

        await self.app(scope, receive, send_with_cors)

    def _preflight(self, origin: str, allowed: bool) -> ASGIApp:
        """204 with the allowed methods and headers, or 403 without any CORS header."""
        if not allowed:
            return error_response(
                403, "forbidden", "You do not have access to this.", headers={"Vary": "Origin"}
            )
        return Response(
            status_code=204,
            headers={
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Credentials": "true",
                "Access-Control-Allow-Methods": ", ".join(ALLOWED_METHODS),
                "Access-Control-Allow-Headers": ", ".join(ALLOWED_HEADERS),
                "Access-Control-Max-Age": str(PREFLIGHT_MAX_AGE_SECONDS),
                "Vary": "Origin",
            },
        )
