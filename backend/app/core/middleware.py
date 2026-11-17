"""The request pipeline, in one place so its order is visible (spec feature 2).

Outermost first: request id and access log, security headers, CORS, the catcher that renders
unhandled errors (so a failure in the size limit, CSRF or a route is caught), request size
limit, CSRF. A response made by any inner layer (a 403, 413 or 500 envelope) still passes out
through the outer ones, so it carries the security headers and the request id.
"""

from fastapi import FastAPI

from app.core.cors import CorsMiddleware
from app.core.csrf import CsrfMiddleware
from app.core.errors import UnhandledErrorMiddleware
from app.core.request_id import RequestIdMiddleware
from app.core.request_size import RequestSizeMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.settings import Settings


def install_middleware(app: FastAPI, settings: Settings, api_prefix: str) -> None:
    """Add the pipeline; Starlette runs the last one added first, hence the reverse order."""
    app.add_middleware(CsrfMiddleware, settings=settings)
    app.add_middleware(RequestSizeMiddleware, max_bytes=settings.max_request_bytes)
    app.add_middleware(UnhandledErrorMiddleware)
    app.add_middleware(CorsMiddleware, origins=settings.cors_origins)
    app.add_middleware(SecurityHeadersMiddleware, settings=settings)
    app.add_middleware(RequestIdMiddleware, api_prefix=api_prefix)
