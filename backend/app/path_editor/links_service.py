"""Replace a path's community links (O03 tab "Path links"): validate each row, then store."""

from collections.abc import Mapping
from urllib.parse import urlsplit

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.media import InvalidUserUrlError, validate_user_url
from app.path_editor.links_schemas import LinkLabelEdit, PathLinkEdit
from app.path_editor.touch import touch_path
from app.roadmap_map.models import PathLink

# design note: the kind select of O03. Kind `link` is absent on purpose: it accepts any https host.
HOSTS_BY_KIND: Mapping[str, frozenset[str]] = {
    "discord": frozenset({"discord.gg", "discord.com", "www.discord.com"}),
    "telegram": frozenset({"t.me", "telegram.me", "telegram.org"}),
    "whatsapp": frozenset({"wa.me", "chat.whatsapp.com", "api.whatsapp.com", "whatsapp.com"}),
    "github": frozenset({"github.com", "www.github.com"}),
    "youtube": frozenset({"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}),
}


def _checked_links(links: list[PathLinkEdit]) -> list[PathLinkEdit]:
    """Every row with a normalized url; 422 naming each bad row (`links.2.url`)."""
    checked: list[PathLinkEdit] = []
    problems: dict[str, str] = {}
    for index, link in enumerate(links):
        try:
            clean = validate_user_url(link.url)
        except InvalidUserUrlError:
            problems[f"links.{index}.url"] = "invalid_url"
            continue
        hosts = HOSTS_BY_KIND.get(link.kind)
        if hosts is not None and urlsplit(clean).hostname not in hosts:
            problems[f"links.{index}.url"] = "link_host_mismatch"
            continue
        checked.append(link.model_copy(update={"url": clean}))
    if problems:
        code = next(iter(problems.values()))
        raise ApiError(422, code, "Some links are invalid.", problems)
    return checked


def replace_links(session: Session, path_id: int, links: list[PathLinkEdit]) -> list[PathLinkEdit]:
    """Replace the path's links with `links` in one transaction; positions are 1..n."""
    checked = _checked_links(links)
    session.execute(delete(PathLink).where(PathLink.path_id == path_id))
    session.add_all(
        PathLink(
            path_id=path_id,
            position=position,
            kind=link.kind,
            label_ar=link.label.ar,
            label_en=link.label.en,
            url=link.url,
        )
        for position, link in enumerate(checked, start=1)
    )
    session.flush()
    touch_path(session, path_id)
    return read_links(session, path_id)


def read_links(session: Session, path_id: int) -> list[PathLinkEdit]:
    """The path's links in order."""
    rows = session.scalars(
        select(PathLink).where(PathLink.path_id == path_id).order_by(PathLink.position)
    )
    return [
        PathLinkEdit(
            kind=row.kind,
            label=LinkLabelEdit(ar=row.label_ar, en=row.label_en),
            url=row.url,
        )
        for row in rows
    ]
