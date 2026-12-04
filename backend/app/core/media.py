"""Media and user URLs (README.md "Media" and "URLs the user supplies").

The database stores a media key (`covers/intro.webp`) or an absolute https URL; `media_url`
turns either into the full URL the frontend receives. Every URL a user or owner types goes
through `validate_user_url` (or the `HttpsUrl` / `AllowedHostUrl` schema types) before it is
stored or linked. `MEDIA_BASE_URL` and `MEDIA_ALLOWED_HOSTS` come from the settings the app
factory passes to `configure`.
"""

import ipaddress
import logging
import re
import unicodedata
from typing import Annotated
from urllib.parse import urlsplit, urlunsplit

from pydantic import AfterValidator, WithJsonSchema
from pydantic_core import PydanticCustomError

from app.core.settings import HOST_NAME, Settings, get_settings

logger = logging.getLogger(__name__)

MAX_URL_LENGTH = 2048
_MEDIA_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9/._-]{0,511}")
_FORBIDDEN_CHARACTERS = re.compile(r"[\s\x00-\x1f\x7f\\]")


class InvalidMediaError(ValueError):
    """A stored media value is neither a key nor an allowed https URL (a data bug).

    The message never includes the value.
    """


class InvalidUserUrlError(ValueError):
    """A user-supplied URL fails the https and host rules (reason `invalid_url`)."""


_settings: Settings | None = None


def configure(settings: Settings) -> None:
    """Use `settings` for the media base and allowed hosts (called by the app factory)."""
    global _settings
    _settings = settings


def _current() -> Settings:
    return _settings if _settings is not None else get_settings()


def _media_hosts(settings: Settings) -> frozenset[str]:
    base_host = urlsplit(settings.media_base_url).hostname or ""
    return frozenset({base_host, *settings.media_allowed_hosts})


def _is_media_key(value: str) -> bool:
    return bool(_MEDIA_KEY.fullmatch(value)) and ".." not in value and "//" not in value


def media_url(stored: str) -> str:
    """The full URL for a stored media key or https URL on a media host; raises otherwise."""
    settings = _current()
    if _is_media_key(stored):
        return f"{settings.media_base_url}/{stored}"
    try:
        return validate_user_url(stored, _media_hosts(settings))
    except InvalidUserUrlError:
        raise InvalidMediaError("stored media value is not a key or an allowed URL") from None


def _valid_host(host: str) -> bool:
    """A public DNS name: not an IP literal, at least two labels, a non-numeric last label."""
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    labels = host.split(".")
    return bool(HOST_NAME.fullmatch(host)) and len(labels) >= 2 and not labels[-1].isdigit()


def validate_user_url(url: str, allowed_hosts: frozenset[str] | None = None) -> str:
    """The trimmed, normalized https URL (lower-case scheme and host), or InvalidUserUrlError.

    Refused: longer than 2048, another scheme, no host, user-info, an IP-literal or
    single-label host, a port outside 1..65535, whitespace, control or
    format (bidi, zero-width) characters, and, when
    `allowed_hosts` is given, a host outside it (exact match, case-insensitive).
    """
    candidate = url.strip()
    if len(candidate) > MAX_URL_LENGTH or _FORBIDDEN_CHARACTERS.search(candidate):
        raise InvalidUserUrlError("invalid url")
    if any(unicodedata.category(char) in ("Cc", "Cf") for char in candidate):
        raise InvalidUserUrlError("invalid url")  # bidi and zero-width format characters
    try:
        parts = urlsplit(candidate)
        port = parts.port
    except ValueError:
        raise InvalidUserUrlError("invalid url") from None
    if port is not None and not 1 <= port <= 65535:
        raise InvalidUserUrlError("invalid url")
    host = (parts.hostname or "").lower()
    if parts.scheme.lower() != "https" or "@" in parts.netloc or not _valid_host(host):
        raise InvalidUserUrlError("invalid url")
    if allowed_hosts is not None and host not in {h.lower() for h in allowed_hosts}:
        raise InvalidUserUrlError("invalid url")
    netloc = host if port is None else f"{host}:{port}"
    return urlunsplit(("https", netloc, parts.path, parts.query, parts.fragment))


def embed_url_allowed(url: str) -> bool:
    """True when `url` may be embedded: https on a host in `MEDIA_ALLOWED_HOSTS`."""
    try:
        validate_user_url(url, frozenset(_current().media_allowed_hosts))
    except InvalidUserUrlError:
        return False
    return True


def _as_schema_error(allowed_hosts: frozenset[str] | None) -> AfterValidator:
    def check(value: str) -> str:
        try:
            return validate_user_url(value, allowed_hosts)
        except InvalidUserUrlError:
            raise PydanticCustomError("invalid_url", "Enter a valid https link.") from None

    return AfterValidator(check)


_URL_SCHEMA = WithJsonSchema({"type": "string", "format": "uri", "maxLength": MAX_URL_LENGTH})

HttpsUrl = Annotated[str, _as_schema_error(None), _URL_SCHEMA]
"""A schema field for a user-typed https URL; refused values give `fields.<name>=invalid_url`."""


def AllowedHostUrl(*hosts: str) -> AfterValidator:
    """Narrow a URL field to some hosts: `Annotated[HttpsUrl, AllowedHostUrl("vimeo.com")]`.

    Hosts match exactly, case-insensitively; a refused value gives `invalid_url`.
    """
    return _as_schema_error(frozenset(host.lower() for host in hosts))


def validate_cover(value: str) -> str:
    """A cover to store: a media key, or an https URL on a media host (normalized).

    Raises InvalidMediaError (value never in the message); surrounding whitespace is refused.
    """
    if value != value.strip() or len(value) > MAX_URL_LENGTH:
        raise InvalidMediaError("cover is not a key or an allowed URL")
    if _is_media_key(value):
        return value
    try:
        return validate_user_url(value, _media_hosts(_current()))
    except InvalidUserUrlError:
        raise InvalidMediaError("cover is not a key or an allowed URL") from None


def _cover_schema_check(value: str) -> str:
    try:
        return validate_cover(value)
    except InvalidMediaError:
        raise PydanticCustomError("invalid_url", "Enter a valid https link.") from None


CoverUrl = Annotated[str, AfterValidator(_cover_schema_check), _URL_SCHEMA]
"""A schema field for a cover a user types: `fields.<name>=invalid_url` unless key or media URL."""


def cover_url_or_none(stored: str | None, owner: str) -> str | None:
    """The full cover URL for a stored value; null when unset or invalid (logged with `owner`).

    `owner` names the row for the log (for example `path web-development`), never the value.
    """
    if stored is None:
        return None
    try:
        return media_url(stored)
    except InvalidMediaError:
        logger.warning("%s cover is not a valid media value", owner)
        return None
