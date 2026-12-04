"""The app shell (the built `index.html`) that every rendered page is poured into.

Fetched from `WEB_SHELL_URL` (an http URL in production, a file path in tests) with a 3 s
timeout and cached for 30 s. A shell without both markers is refused. When a refresh fails the
last good copy keeps serving (retried after 5 s); with no copy at all the page is a 503 and the
web server falls back to the plain shell.
"""

import logging
import re
import urllib.request
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from app.core import clock
from app.core.errors import ApiError
from app.core.settings import Settings
from app.seo.brand import Lang
from app.seo.cache import TtlCache

logger = logging.getLogger(__name__)

HEAD_MARKER = "<!--tadrij:head-->"
BODY_MARKER = "<!--tadrij:body-->"
FETCH_TIMEOUT_SECONDS = 3
MAX_SHELL_BYTES = 2_000_000
SHELL_TTL = timedelta(seconds=30)
RETRY_AFTER = timedelta(seconds=5)

_HTML_TAG = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
# The shell's own placeholder title, icon and manifest link: the page's head replaces them.
_PLACEHOLDERS = re.compile(
    r"<title\b[^>]*>.*?</title>\s*|<link\s+rel=\"(?:icon|manifest)\"[^>]*>\s*",
    re.IGNORECASE | re.DOTALL,
)


class ShellUnavailableError(Exception):
    """The shell cannot be read or lacks a marker."""


def _without_credentials(url: str) -> str:
    """`url` as `scheme://host[:port]/path`: no user info, query or fragment, safe to log."""
    parts = urlsplit(url)
    if not parts.scheme:
        return url
    port = f":{parts.port}" if parts.port else ""
    return f"{parts.scheme}://{parts.hostname}{port}{parts.path}"


def _read(location: str) -> str:
    if "://" not in location:
        return Path(location).read_text(encoding="utf-8")
    request = urllib.request.Request(location, headers={"Accept": "text/html"})  # noqa: S310 - http(s) only, validated in Settings
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:  # noqa: S310
        if response.status != 200:
            raise ShellUnavailableError(f"status {response.status}")
        return str(response.read(MAX_SHELL_BYTES).decode("utf-8"))


def fetch_shell(location: str) -> str:
    """The shell text at `location`; raises `ShellUnavailableError` if unreadable or unmarked."""
    try:
        text = _read(location)
    except (OSError, ValueError, ShellUnavailableError) as error:
        logger.error(
            "shell unavailable: %s (%s)", _without_credentials(location), type(error).__name__
        )
        raise ShellUnavailableError from None
    if HEAD_MARKER not in text or BODY_MARKER not in text:
        logger.error("shell lacks a marker: %s", _without_credentials(location))
        raise ShellUnavailableError
    return text


class ShellProvider:
    """The cached shell of one app."""

    def __init__(self) -> None:
        self._cache: TtlCache[str] = TtlCache(SHELL_TTL, max_entries=1)

    def get(self, settings: Settings) -> str:
        """The shell, from the cache while fresh; 503 `service_unavailable` when there is none."""
        now = clock.now()
        fresh = self._cache.get("shell", now)
        if fresh is not None:
            return fresh
        try:
            text = fetch_shell(settings.web_shell_url)
        except ShellUnavailableError:
            stale = self._cache.get_stale("shell")
            if stale is None:
                raise ApiError(
                    503, "service_unavailable", "The service is temporarily unavailable."
                ) from None
            self._cache.put("shell", stale, now, RETRY_AFTER)
            return stale
        self._cache.put("shell", text, now)
        return text


def fill_shell(shell: str, lang: Lang, head: str, body: str) -> str:
    """The shell with `<html lang dir>` set, its placeholder title, icon and manifest link
    removed and the two markers replaced. `head` and `body` are already escaped."""
    direction = "rtl" if lang == "ar" else "ltr"
    page = _HTML_TAG.sub(lambda _: f'<html lang="{lang}" dir="{direction}">', shell, count=1)
    page = _PLACEHOLDERS.sub("", page)
    return page.replace(HEAD_MARKER, head, 1).replace(BODY_MARKER, body, 1)
