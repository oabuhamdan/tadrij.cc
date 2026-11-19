"""Password hashing: argon2id through `argon2-cffi` with its defaults (RFC 9106, second
recommendation). Only the PHC hash string is ever stored (CLAUDE.md "argon2id passwords")."""

from argon2 import PasswordHasher

_HASHER = PasswordHasher()


def hash_password(plain: str) -> str:
    """The argon2id PHC string of `plain` (`$argon2id$v=19$...`), salted per call."""
    return _HASHER.hash(plain)
