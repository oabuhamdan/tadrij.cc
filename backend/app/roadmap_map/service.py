"""Map rules: which paths open, how nodes are ordered and which fields may be null."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.i18n import Localized
from app.core.media import InvalidMediaError, InvalidUserUrlError, media_url, validate_user_url
from app.roadmap_map.levels import level_counts
from app.roadmap_map.models import PathLink, PathProfile, TopicLink, TopicProfile
from app.roadmap_map.schemas import MapNode, PathLinkOut, PathMap
from app.roadmaps.models import Path, Topic
from app.roadmaps.schemas import Hours, Owner
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)


def get_path_map(session: Session, slug: str) -> PathMap | None:
    """The map of a live path, or None; decides visibility, order and null-safe fields.

    Only `live` paths open (a draft, a coming-soon path and an unknown slug are all None, so
    nothing leaks about existence). Nodes come in route order (step, then position); a node
    without a `topic_profile` row has null coordinates and description, and the frontend lays
    it out. Links with a stored url that fails the https check are dropped and logged by path
    slug. Four queries plus the level count, whatever the number of topics.
    """
    row = session.execute(
        select(Path, PathProfile.last_reviewed_on)
        .outerjoin(PathProfile, PathProfile.path_id == Path.id)
        .options(joinedload(Path.owner))
        .where(Path.slug == slug, Path.status == "live")
    ).one_or_none()
    if row is None:
        return None
    path, last_reviewed_on = row
    if path.owner is None or path.audience is None:
        return None  # unreachable: `live_is_complete` guarantees both
    topics = _topics(session, path.id)
    return PathMap(
        slug=path.slug,
        title=Localized(ar=path.title_ar, en=path.title_en),
        summary=Localized(ar=path.summary_ar, en=path.summary_en),
        audience=path.audience,
        hours=Hours(
            essentials=path.hours_essentials or 0,
            practitioner=path.hours_practitioner or 0,
            mastery=path.hours_mastery or 0,
        ),
        owner=_owner(path.owner),
        last_reviewed_on=last_reviewed_on,
        links=_links(session, path),
        topic_count=sum(1 for topic, _ in topics if topic.kind == "topic"),
        nodes=_nodes(session, topics),
    )


def _topics(session: Session, path_id: int) -> list[tuple[Topic, TopicProfile | None]]:
    """Every node of the path with its profile, in route order."""
    rows = session.execute(
        select(Topic, TopicProfile)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path_id)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    return [(topic, profile) for topic, profile in rows]


def _nodes(session: Session, topics: list[tuple[Topic, TopicProfile | None]]) -> list[MapNode]:
    """Map nodes in route order, with each node's `comes_after` slugs from one query."""
    ids = [topic.id for topic, _ in topics]
    slug_of = {topic.id: topic.slug for topic, _ in topics}
    after: dict[int, set[int]] = {}
    for link in session.scalars(select(TopicLink).where(TopicLink.topic_id.in_(ids))):
        after.setdefault(link.topic_id, set()).add(link.after_topic_id)
    levels = level_counts(session, ids)
    order = {topic.id: index for index, (topic, _) in enumerate(topics)}
    return [
        MapNode(
            slug=topic.slug,
            kind=topic.kind,
            title=Localized(ar=topic.title_ar, en=topic.title_en),
            short_title=Localized(ar=topic.short_title_ar, en=topic.short_title_en),
            description=_description(profile),
            step=topic.step,
            step_position=topic.step_position,
            map_x=profile.map_x if profile else None,
            map_y=profile.map_y if profile else None,
            available_levels=levels.get(topic.id, 0),
            comes_after=[
                slug_of[i]
                for i in sorted(after.get(topic.id, ()), key=lambda i: order[i])
                if i in slug_of
            ],
        )
        for topic, profile in topics
    ]


def _description(profile: TopicProfile | None) -> Localized | None:
    """The bilingual description, or None unless both languages are stored."""
    if profile is None or profile.description_ar is None or profile.description_en is None:
        return None
    return Localized(ar=profile.description_ar, en=profile.description_en)


def _links(session: Session, path: Path) -> list[PathLinkOut]:
    """The owner's links in order; one whose url is not valid https is dropped and logged."""
    stored = session.scalars(
        select(PathLink).where(PathLink.path_id == path.id).order_by(PathLink.position)
    )
    links: list[PathLinkOut] = []
    for link in stored:
        try:
            url = validate_user_url(link.url)
        except InvalidUserUrlError:
            logger.warning("path %s has a link with an invalid url", path.slug)
            continue
        links.append(
            PathLinkOut(
                kind=link.kind,
                label=Localized(ar=link.label_ar, en=link.label_en),
                url=url,
            )
        )
    return links


def _owner(trainer: Trainer) -> Owner:
    """The owner as the header shows them."""
    return Owner(
        slug=trainer.slug,
        name=Localized(ar=trainer.name_ar, en=trainer.name_en),
        portrait=trainer.portrait,
        photo_url=_photo_url(trainer),
    )


def _photo_url(trainer: Trainer) -> str | None:
    """The photo as a full URL; an invalid stored value becomes null and is logged by slug."""
    if trainer.photo is None:
        return None
    try:
        return media_url(trainer.photo)
    except InvalidMediaError:
        logger.warning("trainer %s photo is not a valid media value", trainer.slug)
        return None
