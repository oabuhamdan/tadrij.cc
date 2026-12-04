"""Google as an OpenID Connect provider: the authorization URL and the code exchange.

The only module that talks to Google (ADR 0016). `fetch_identity` is the seam tests replace;
it returns a checked identity or raises `GoogleSignInError`, whose message never carries a code,
token or address. The ID token is verified here: signature against Google's published keys,
issuer, audience, expiry and the nonce this login started with.
"""

from dataclasses import dataclass
from urllib.parse import urlencode

import httpx
from authlib.integrations.httpx_client import OAuth2Client
from joserfc import jwt
from joserfc.jwk import KeySet

from app.core import clock
from app.core.settings import Settings

AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 - a public endpoint, not a secret
JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
SCOPE = "openid email profile"
TIMEOUT_SECONDS = 10
CLOCK_LEEWAY_SECONDS = 30
CALLBACK_PATH = "/api/auth/google/callback"


class GoogleSignInError(Exception):
    """The Google sign-in could not be completed; the message is the failure type only."""


@dataclass(frozen=True)
class GoogleIdentity:
    """What Google vouches for: a stable subject, an address and whether Google verified it."""

    subject: str
    email: str
    email_verified: bool
    name: str


def callback_url(settings: Settings) -> str:
    """The redirect URI registered with Google: the API callback on the public origin."""
    return f"{settings.public_base_url}{CALLBACK_PATH}"


def authorization_url(settings: Settings, state: str, nonce: str) -> str:
    """Where to send the browser to sign in with Google."""
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": callback_url(settings),
            "response_type": "code",
            "scope": SCOPE,
            "state": state,
            "nonce": nonce,
            "prompt": "select_account",
        }
    )
    return f"{AUTHORIZATION_URL}?{query}"


def _claims_registry(settings: Settings, nonce: str) -> jwt.JWTClaimsRegistry:
    """The ID token checks: issuer, audience (our client), expiry, subject and the nonce, on
    the app clock."""
    return jwt.JWTClaimsRegistry(
        now=lambda: int(clock.now().timestamp()),
        leeway=CLOCK_LEEWAY_SECONDS,
        iss={"essential": True, "values": ISSUERS},
        aud={"essential": True, "value": settings.google_client_id},
        exp={"essential": True},
        sub={"essential": True},
        nonce={"essential": True, "value": nonce},
    )


def _identity_from(claims: dict[str, object]) -> GoogleIdentity:
    subject = claims.get("sub")
    email = claims.get("email")
    name = claims.get("name")
    if not isinstance(subject, str) or not isinstance(email, str):
        raise GoogleSignInError("IncompleteClaims")
    return GoogleIdentity(
        subject=subject,
        email=email,
        email_verified=claims.get("email_verified") in (True, "true"),
        name=name if isinstance(name, str) else "",
    )


def fetch_identity(settings: Settings, code: str, nonce: str) -> GoogleIdentity:
    """Exchange the authorization `code` for an ID token and return the verified identity.

    Every failure (network, refused code, bad signature, wrong audience or nonce) is one
    `GoogleSignInError`, so the caller shows one generic message.
    """
    try:
        with OAuth2Client(
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            redirect_uri=callback_url(settings),
            token_endpoint_auth_method="client_secret_post",  # noqa: S106 - a method name
            timeout=TIMEOUT_SECONDS,
        ) as client:
            token = client.fetch_token(TOKEN_URL, code=code, grant_type="authorization_code")
        keys = httpx.get(JWKS_URL, timeout=TIMEOUT_SECONDS).raise_for_status().json()
        decoded = jwt.decode(str(token["id_token"]), KeySet.import_key_set(keys), ["RS256"])
        _claims_registry(settings, nonce).validate(decoded.claims)
        return _identity_from(decoded.claims)
    except GoogleSignInError:
        raise
    except Exception as exc:
        raise GoogleSignInError(type(exc).__qualname__) from None
