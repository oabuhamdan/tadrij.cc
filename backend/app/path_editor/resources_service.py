"""Create, replace and delete the resources of one level (O03 "resources").

Rules: `url` is required unless the kind is `project` (a project with a url is
`url_not_allowed`), every url passes `validate_user_url` (https), an optional text is filled in
both languages or neither (`both_languages`), a level holds 20 resources, and ids and positions
of resources a call does not touch never change.
"""

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.media import InvalidUserUrlError, validate_user_url
from app.path_editor.levels_schemas import (
    EditorMaybeBlock300,
    EditorMaybeBlock500,
    EditorMaybeLine160,
    LevelEdit,
    ResourceBody,
    ResourceEdit,
)
from app.path_editor.levels_service import read_level
from app.path_editor.lookup import find_topic, lock_path
from app.path_editor.touch import touch_path
from app.roadmap_map.models import Resource, ResourceLink, ResourceStep, TopicLevel

MAX_RESOURCES = 20
OptionalText = EditorMaybeLine160 | EditorMaybeBlock300 | EditorMaybeBlock500 | None


def _both_or_neither(
    text: OptionalText, field: str, problems: dict[str, str]
) -> tuple[str | None, str | None]:
    """The (ar, en) of an optional text, or (None, None); one language alone is a problem."""
    if text is None or (text.ar is None and text.en is None):
        return None, None
    if text.ar is None or text.en is None:
        problems[field] = "both_languages"
        return None, None
    return text.ar, text.en


def _checked_url(body: ResourceBody, problems: dict[str, str]) -> str | None:
    """The normalized main url; a project has none, any other kind needs a valid one."""
    raw = (body.url or "").strip()
    if body.kind == "project":
        if raw:
            problems["url"] = "url_not_allowed"
        return None
    if not raw:
        problems["url"] = "missing"
        return None
    return _valid_url(raw, "url", problems)


def _valid_url(raw: str, field: str, problems: dict[str, str]) -> str | None:
    try:
        return validate_user_url(raw)
    except InvalidUserUrlError:
        problems[field] = "invalid_url"
        return None


def _column_values(body: ResourceBody) -> tuple[dict[str, object], list[str]]:
    """Resource columns from the body and the urls of its extra links; 422 on any problem."""
    problems: dict[str, str] = {}
    meta = _both_or_neither(body.meta, "meta", problems)
    about = _both_or_neither(body.about, "about", problems)
    done_when = _both_or_neither(body.done_when, "done_when", problems)
    tip = _both_or_neither(body.tip, "tip", problems)
    url = _checked_url(body, problems)
    link_urls: list[str] = []
    for index, link in enumerate(body.links):
        clean = _valid_url(link.url.strip(), f"links.{index}.url", problems)
        link_urls.append(clean or "")
    if problems:
        code = next(iter(problems.values()))
        code = "validation_error" if code == "missing" else code
        raise ApiError(422, code, "Some fields are invalid.", problems)
    values: dict[str, object] = {
        "kind": body.kind,
        "language": "ar" if body.kind == "project" else body.language,
        "title_ar": body.title.ar,
        "title_en": body.title.en,
        "meta_ar": meta[0],
        "meta_en": meta[1],
        "url": url,
        "about_ar": about[0],
        "about_en": about[1],
        "done_when_ar": done_when[0],
        "done_when_en": done_when[1],
        "tip_ar": tip[0],
        "tip_en": tip[1],
    }
    return values, link_urls


def _write_children(
    session: Session, resource_id: int, body: ResourceBody, link_urls: list[str]
) -> None:
    """Replace the resource's steps and extra links with the body's lists, positions 1..n."""
    session.execute(delete(ResourceStep).where(ResourceStep.resource_id == resource_id))
    session.execute(delete(ResourceLink).where(ResourceLink.resource_id == resource_id))
    session.add_all(
        ResourceStep(resource_id=resource_id, position=position, text_ar=s.ar, text_en=s.en)
        for position, s in enumerate(body.steps, start=1)
    )
    session.add_all(
        ResourceLink(
            resource_id=resource_id,
            position=position,
            label_ar=link.label.ar,
            label_en=link.label.en,
            url=url,
        )
        for position, (link, url) in enumerate(zip(body.links, link_urls, strict=True), start=1)
    )
    session.flush()


def _level(session: Session, path_id: int, topic_slug: str, depth: int) -> TopicLevel | None:
    """The offered level `depth` of the topic in this path (locks the path first)."""
    lock_path(session, path_id)
    topic = find_topic(session, path_id, topic_slug)
    return session.scalar(
        select(TopicLevel).where(TopicLevel.topic_id == topic.id, TopicLevel.depth == depth)
    )


def _own_resource(session: Session, level: TopicLevel | None, resource_id: int) -> Resource:
    """The resource when it sits on this level; 404 `resource_not_found` otherwise."""
    resource = (
        session.scalar(
            select(Resource).where(Resource.id == resource_id, Resource.level_id == level.id)
        )
        if level is not None
        else None
    )
    if resource is None:
        raise ApiError(404, "resource_not_found", "This resource does not exist.")
    return resource


def _edit_of(session: Session, level: TopicLevel, resource_id: int) -> ResourceEdit:
    topic_level: LevelEdit = read_level(session, level.topic_id, level.depth)
    return next(r for r in topic_level.resources if r.id == resource_id)


def create_resource(
    session: Session, path_id: int, topic_slug: str, depth: int, body: ResourceBody
) -> ResourceEdit:
    """Append a resource at position max+1; 409 `level_not_offered` or `too_many_resources`."""
    level = _level(session, path_id, topic_slug, depth)
    if level is None:
        raise ApiError(409, "level_not_offered", "Offer this level before adding resources.")
    values, link_urls = _column_values(body)
    count, last = session.execute(
        select(func.count(), func.coalesce(func.max(Resource.position), 0)).where(
            Resource.level_id == level.id
        )
    ).one()
    if count >= MAX_RESOURCES:
        raise ApiError(409, "too_many_resources", "A level has at most 20 resources.")
    resource = Resource(level_id=level.id, position=last + 1, **values)
    session.add(resource)
    session.flush()
    _write_children(session, resource.id, body, link_urls)
    touch_path(session, path_id)
    return _edit_of(session, level, resource.id)


def replace_resource(
    session: Session,
    path_id: int,
    topic_slug: str,
    depth: int,
    resource_id: int,
    body: ResourceBody,
) -> ResourceEdit:
    """Replace every field, step and link of the resource; its id and position stay."""
    level = _level(session, path_id, topic_slug, depth)
    resource = _own_resource(session, level, resource_id)
    values, link_urls = _column_values(body)
    for column, value in values.items():
        setattr(resource, column, value)
    session.flush()
    _write_children(session, resource.id, body, link_urls)
    touch_path(session, path_id)
    assert level is not None
    return _edit_of(session, level, resource.id)


def delete_resource(
    session: Session, path_id: int, topic_slug: str, depth: int, resource_id: int
) -> None:
    """Remove the resource; the ones after it move up one place, in order, to close the gap."""
    level = _level(session, path_id, topic_slug, depth)
    resource = _own_resource(session, level, resource_id)
    session.execute(delete(Resource).where(Resource.id == resource.id))
    later = session.scalars(
        select(Resource.id)
        .where(Resource.level_id == resource.level_id, Resource.position > resource.position)
        .order_by(Resource.position)
    ).all()
    for offset, later_id in enumerate(later):
        session.execute(
            update(Resource)
            .where(Resource.id == later_id)
            .values(position=resource.position + offset)
        )
    touch_path(session, path_id)
