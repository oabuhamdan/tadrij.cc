"""CSRF protection by signed double submit (spec feature 2 "CSRF").

`GET /api/csrf` hands out a token (random part + `.` + its HMAC with `SECRET_KEY`) in the body
and in the `masar_csrf` cookie. Every POST, PUT, PATCH and DELETE must echo it in
`X-CSRF-Token`, matching the cookie and correctly signed, and an `Origin` header, when sent,
must be a configured origin or the request's own. Anything else is 403 `csrf_failed`.
Item 3 may bind the token to the session; this header and cookie contract stays.
"""

import hashlib
import hmac
import secrets
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from starlette.datastructures import Headers
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.access import public
from app.core.errors import error_response
from app.core.settings import Settings

COOKIE_NAME = "masar_csrf"
HEADER_NAME = "X-CSRF-Token"
CHECKED_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
MAX_TOKEN_LENGTH = 128
FAILED_MESSAGE = "The request could not be verified. Reload the page and try again."


def _signature(secret_key: str, nonce: str) -> str:
    return hmac.new(secret_key.encode(), nonce.encode(), hashlib.sha256).hexdigest()


def new_token(secret_key: str) -> str:
    """A fresh token: 32 random url-safe bytes, a dot, and their HMAC-SHA256."""
    nonce = secrets.token_urlsafe(32)
    return f"{nonce}.{_signature(secret_key, nonce)}"


def is_signed(token: str, secret_key: str) -> bool:
    """True when `token` carries a valid signature made with `secret_key`."""
    if len(token) > MAX_TOKEN_LENGTH or token.count(".") != 1:
        return False
    nonce, signature = token.split(".")
    expected = _signature(secret_key, nonce).encode()
    return bool(nonce) and hmac.compare_digest(signature.encode(), expected)


def _own_origin(connection: HTTPConnection) -> str:
    """`scheme://host[:port]` of the request itself, as a browser would send it."""
    return f"{connection.url.scheme}://{connection.url.netloc}"


def _passes(scope: Scope, settings: Settings) -> bool:
    """The double-submit and origin checks for one state-changing request."""
    connection = HTTPConnection(scope)
    header = Headers(scope=scope).get(HEADER_NAME.lower(), "")
    cookie = connection.cookies.get(COOKIE_NAME, "")
    if not header or not hmac.compare_digest(header.encode(), cookie.encode()):
        return False
    if not is_signed(header, settings.secret_key):
        return False
    origin = connection.headers.get("origin")
    return origin is None or origin in settings.cors_origins or origin == _own_origin(connection)


class CsrfMiddleware:
    """Refuse state-changing requests that fail the CSRF checks (GET, HEAD, OPTIONS pass)."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        checked = scope["type"] == "http" and scope["method"] in CHECKED_METHODS
        if checked and not _passes(scope, self.settings):
            response = error_response(403, "csrf_failed", FAILED_MESSAGE)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


class CsrfTokenOut(BaseModel):
    """The token to send back in `X-CSRF-Token`."""

    token: str


router = APIRouter(tags=["security"], dependencies=[Depends(public)])


def _settings(connection: HTTPConnection) -> Settings:
    settings: Settings = connection.app.state.settings
    return settings


@router.get("/csrf")
def csrf_token(
    response: Response,
    settings: Annotated[Settings, Depends(_settings)],
    # Not length-limited here: a garbled cookie is replaced, never a reason to refuse.
    current: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> CsrfTokenOut:
    """The browser's token: the cookie's when it is still validly signed, else a new one.

    Keeping a valid token means two open tabs never invalidate each other's token.
    """
    token = current if current and is_signed(current, settings.secret_key) else None
    token = token or new_token(settings.secret_key)
    response.set_cookie(
        COOKIE_NAME,
        token,
        path="/",
        samesite="lax",
        secure=settings.masar_env != "development",
        httponly=False,  # the client reads it to echo it in the header
    )
    return CsrfTokenOut(token=token)
