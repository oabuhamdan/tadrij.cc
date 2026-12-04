"""Signed, expiring tokens carried in emailed links and the Google state cookie (ADR 0016).

`itsdangerous` signs a small JSON payload with a key derived from `SECRET_KEY` and a salt per
purpose, so a token made for one purpose never opens another. Ages are measured on the app
clock (`app.core.clock`), so a frozen test clock decides expiry like the rest of the app.
Nothing here is stored: a token is valid by its signature, its age and, for password reset,
its binding to the account's current password hash.
"""

import hashlib
from datetime import timedelta
from enum import StrEnum
from typing import Any

from itsdangerous import BadData, TimestampSigner, URLSafeTimedSerializer

from app.core import clock

VERIFY_EMAIL_LIFETIME = timedelta(days=3)
RESET_PASSWORD_LIFETIME = timedelta(hours=1)
GOOGLE_STATE_LIFETIME = timedelta(minutes=10)
MAX_TOKEN_LENGTH = 1024


class Purpose(StrEnum):
    """What a token may be used for; also its signing salt."""

    verify_email = "verify-email"
    reset_password = "reset-password"  # noqa: S105 - a purpose label, not a password
    google_state = "google-state"


_LIFETIMES = {
    Purpose.verify_email: VERIFY_EMAIL_LIFETIME,
    Purpose.reset_password: RESET_PASSWORD_LIFETIME,
    Purpose.google_state: GOOGLE_STATE_LIFETIME,
}


class _AppClockSigner(TimestampSigner):
    """A timestamp signer that reads the app clock instead of the system clock."""

    def get_timestamp(self) -> int:
        return int(clock.now().timestamp())


def _serializer(secret_key: str, purpose: Purpose) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(secret_key, salt=purpose.value, signer=_AppClockSigner)


def issue(secret_key: str, purpose: Purpose, payload: dict[str, Any]) -> str:
    """A url-safe token for `payload`, valid for the purpose's lifetime."""
    return str(_serializer(secret_key, purpose).dumps(payload))


def read(secret_key: str, purpose: Purpose, token: str) -> dict[str, Any] | None:
    """The payload of a genuine, unexpired token of `purpose`; None for anything else (bad
    signature, wrong purpose, expired, malformed, oversized)."""
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    max_age = int(_LIFETIMES[purpose].total_seconds())
    try:
        payload = _serializer(secret_key, purpose).loads(token, max_age=max_age)
    except BadData:
        return None
    return payload if isinstance(payload, dict) else None


def password_fingerprint(password_hash: str) -> str:
    """A short digest of the password hash a reset token is bound to: it changes with the
    password, so the token dies once the password is reset (the hash itself never leaves)."""
    return hashlib.sha256(password_hash.encode()).hexdigest()[:24]
