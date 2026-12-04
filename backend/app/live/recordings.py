"""Turn a stored recording URL into a privacy-friendly embed URL, or refuse (README.md "Media")."""

import re
from urllib.parse import parse_qs, urlsplit

from app.core.media import InvalidUserUrlError, embed_url_allowed, validate_user_url

# Seed ids are readable samples, not 11-character YouTube ids, so the length is loose.
_YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{3,32}")
_VIMEO_ID = re.compile(r"[0-9]{1,12}")
_YOUTUBE_HOSTS = frozenset(
    {"www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be", "www.youtube-nocookie.com"}
)
_VIMEO_HOSTS = frozenset({"vimeo.com", "www.vimeo.com", "player.vimeo.com"})
YOUTUBE_EMBED_HOST = "www.youtube-nocookie.com"
VIMEO_EMBED_HOST = "player.vimeo.com"


def embed_url(url: str) -> str | None:
    """The embed URL of a YouTube (watch, youtu.be, embed) or Vimeo (numeric id) link, on a
    host in `MEDIA_ALLOWED_HOSTS`; None for any other host, an invalid id or an invalid URL."""
    try:
        parts = urlsplit(validate_user_url(url))
    except InvalidUserUrlError:
        return None
    host = parts.hostname or ""
    if host in _YOUTUBE_HOSTS:
        video = _youtube_id(host, parts.path, parts.query)
        return _on_allowed_host(YOUTUBE_EMBED_HOST, f"/embed/{video}") if video else None
    if host in _VIMEO_HOSTS:
        video = _vimeo_id(host, parts.path)
        return _on_allowed_host(VIMEO_EMBED_HOST, f"/video/{video}") if video else None
    return None


def _youtube_id(host: str, path: str, query: str) -> str | None:
    if host == "youtu.be":
        candidate = path.removeprefix("/")
    elif path.startswith("/embed/"):
        candidate = path.removeprefix("/embed/")
    elif path == "/watch":
        candidate = (parse_qs(query).get("v") or [""])[0]
    else:
        return None
    return candidate if _YOUTUBE_ID.fullmatch(candidate) else None


def _vimeo_id(host: str, path: str) -> str | None:
    candidate = path.removeprefix("/video/") if host == "player.vimeo.com" else path[1:]
    return candidate if _VIMEO_ID.fullmatch(candidate) else None


def _on_allowed_host(host: str, path: str) -> str | None:
    embed = f"https://{host}{path}"
    return embed if embed_url_allowed(embed) else None
