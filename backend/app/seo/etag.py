"""`If-None-Match` handling shared by the page and the preview routes."""


def matches(header: str | None, etag: str) -> bool:
    """True when an `If-None-Match` header lists `etag` (weak validators compare equal)."""
    if header is None:
        return False
    tags = [tag.strip().removeprefix("W/") for tag in header.split(",")]
    return "*" in tags or etag in tags
