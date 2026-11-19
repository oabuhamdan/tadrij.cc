"""Password hashing: argon2id through `argon2-cffi` with its defaults (RFC 9106, second
recommendation). Only the PHC hash string is ever stored (CLAUDE.md "argon2id passwords")."""

import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_HASHER = PasswordHasher()
# A hash of a random password, made once at import (not on first use, which would make the
# first unknown-email sign-in slower than the rest): see `dummy_hash`.
_DUMMY_HASH = _HASHER.hash(secrets.token_urlsafe(32))


def hash_password(plain: str) -> str:
    """The argon2id PHC string of `plain` (`$argon2id$v=19$...`), salted per call."""
    return _HASHER.hash(plain)


def verify_password(password_hash: str, plain: str) -> bool:
    """Whether `plain` is the password of `password_hash`; False on a mismatch or a malformed
    hash, never an exception."""
    try:
        return _HASHER.verify(password_hash, plain)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """Whether the hash was made with weaker parameters than today's defaults."""
    return _HASHER.check_needs_rehash(password_hash)


def dummy_hash() -> str:
    """The per-process hash of a random password: signing in with an unknown email verifies
    against it, so the answer takes as long as for a wrong password (spec feature 2)."""
    return _DUMMY_HASH
