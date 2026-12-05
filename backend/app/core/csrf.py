"""CSRF protection by signed double submit (spec feature 2 "CSRF").

`GET /api/csrf` hands out a token (random part + `.` + its HMAC with `SECRET_KEY`) in the body
and in the `tadrij_csrf` cookie. Every POST, PUT, PATCH and DELETE must echo it in
`X-CSRF-Token`, matching the cookie and correctly signed, and an `Origin` header, when sent,
must be a configured origin or the request's own. Anything else is 403 `csrf_failed`.

The signature also covers the session the token was issued for (a hash of the `tadrij_session`
cookie, empty when signed out), so a token taken from one session is refused on another and a
signed-out token stops working once the browser signs in (SEC-02). Sign-in, sign-up and sign-out
set a fresh `tadrij_csrf` cookie with the session cookie (`set_token_cookie`).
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

COOKIE_NAME = "tadrij_csrf"
SESSION_COOKIE_NAME = "tadrij_session"  # the auth feature's cookie; only its hash is read here
HEADER_NAME = "X-CSRF-Token"
CHECKED_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
MAX_TOKEN_LENGTH = 128
# Routes a model calls with a bearer token (ADR 0017); exempt from CSRF only when the request
# carries no session cookie, so a browser session is still checked.
MODEL_ROUTE_PREFIX = "/api/ai/"
MODEL_ROUTE_EXACT = "/api/mcp"
FAILED_MESSAGE = "The request could not be verified. Reload the page and try again."


def session_binding(session_cookie: str | None) -> str:
    """What a token is bound to: the SHA-256 of the session cookie value, empty when signed out."""
    if not session_cookie:
        return ""
    return hashlib.sha256(session_cookie.encode()).hexdigest()


def _signature(secret_key: str, nonce: str, binding: str) -> str:
    message = f"{nonce}|{binding}"
    return hmac.new(secret_key.encode(), message.encode(), hashlib.sha256).hexdigest()


def new_token(secret_key: str, session_cookie: str | None) -> str:
    """A fresh token for the session named by `session_cookie` (None: signed out): 32 random
    url-safe bytes, a dot, and their HMAC-SHA256 together with the session binding."""
    nonce = secrets.token_urlsafe(32)
    return f"{nonce}.{_signature(secret_key, nonce, session_binding(session_cookie))}"


def is_signed(token: str, secret_key: str, session_cookie: str | None) -> bool:
    """True when `token` was signed with `secret_key` for the session named by `session_cookie`."""
    if len(token) > MAX_TOKEN_LENGTH or token.count(".") != 1:
        return False
    nonce, signature = token.split(".")
    expected = _signature(secret_key, nonce, session_binding(session_cookie)).encode()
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
    if not is_signed(header, settings.secret_key, connection.cookies.get(SESSION_COOKIE_NAME)):
        return False
    origin = connection.headers.get("origin")
    return origin is None or origin in settings.cors_origins or origin == _own_origin(connection)


def _is_cookieless_token_route(scope: Scope) -> bool:
    """True for a model route called without a session cookie (no browser, nothing to forge)."""
    path = scope["path"]
    if path != MODEL_ROUTE_EXACT and not path.startswith(MODEL_ROUTE_PREFIX):
        return False
    return SESSION_COOKIE_NAME not in HTTPConnection(scope).cookies


class CsrfMiddleware:
    """Refuse state-changing requests that fail the CSRF checks (GET, HEAD, OPTIONS pass)."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        checked = scope["type"] == "http" and scope["method"] in CHECKED_METHODS
        if checked and _is_cookieless_token_route(scope):
            checked = False
        if checked and not _passes(scope, self.settings):
            response = error_response(403, "csrf_failed", FAILED_MESSAGE)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


class CsrfTokenOut(BaseModel):
    """The token to send back in `X-CSRF-Token`."""

    token: str


def set_token_cookie(response: Response, settings: Settings, token: str) -> None:
    """Put `token` in the `tadrij_csrf` cookie (readable by the client, which echoes it)."""
    response.set_cookie(
        COOKIE_NAME,
        token,
        path="/",
        samesite="lax",
        secure=settings.app_env != "development",
        httponly=False,
    )


def reissue_token(response: Response, settings: Settings, session_cookie: str | None) -> None:
    """A new token bound to the session just started (or, with None, ended) on `response`."""
    set_token_cookie(response, settings, new_token(settings.secret_key, session_cookie))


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
    session_cookie: Annotated[str | None, Cookie(alias=SESSION_COOKIE_NAME)] = None,
) -> CsrfTokenOut:
    """The browser's token: the cookie's when still validly signed for this session, else a new one.

    Keeping a valid token means two open tabs never invalidate each other's token.
    """
    valid = current and is_signed(current, settings.secret_key, session_cookie)
    token = current if valid and current else new_token(settings.secret_key, session_cookie)
    set_token_cookie(response, settings, token)
    return CsrfTokenOut(token=token)
