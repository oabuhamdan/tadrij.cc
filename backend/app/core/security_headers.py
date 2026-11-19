"""Security headers on every API response (CLAUDE.md "Transport and headers").

The API serves JSON only, so its CSP allows nothing. The web app's CSP is set by the web
server (Vite preview, nginx), not here. HSTS is sent in production only.
"""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.settings import Settings

API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
HSTS = "max-age=31536000; includeSubDomains"
# The interactive API docs (development and test only) load their own scripts and styles.
_DOCS_PATHS = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc"})
# A route may set its own `Cache-Control` (public, non-personal data such as `GET /api/site`);
# every other response gets `no-store`. A response that sets a cookie (a session) always does.
_ROUTE_MAY_SET = frozenset({"Cache-Control"})


def security_headers(settings: Settings) -> dict[str, str]:
    """The headers every API response carries under `settings`."""
    headers = {
        "Content-Security-Policy": API_CSP,
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "X-Frame-Options": "DENY",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Cache-Control": "no-store",
    }
    if settings.is_production:
        headers["Strict-Transport-Security"] = HSTS
    return headers


class SecurityHeadersMiddleware:
    """Set the security headers on every response, errors included.

    `Cache-Control` defaults to `no-store` and is kept only when the route set it itself and
    the response sets no cookie.
    """

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.headers = security_headers(settings)
        self.docs_enabled = not settings.is_production

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        skip_csp = self.docs_enabled and scope["path"] in _DOCS_PATHS

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                sets_cookie = "set-cookie" in headers
                for name, value in self.headers.items():
                    if skip_csp and name == "Content-Security-Policy":
                        continue
                    if name in _ROUTE_MAY_SET and name in headers and not sets_cookie:
                        continue
                    headers[name] = value
            await send(message)

        await self.app(scope, receive, send_with_headers)
