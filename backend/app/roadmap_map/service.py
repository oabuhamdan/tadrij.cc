"""Map rules: which paths open, how nodes are ordered and which fields may be null."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.i18n import Localized
from app.core.media import InvalidMediaError, InvalidUserUrlError, media_url, validate_user_url
from app.roadmap_map.depth_positions import depth_positions, position_at
from app.roadmap_map.depth_trail import bypass_hidden
from app.roadmap_map.levels import (
    level_checklists,
    level_counts,
    level_outcomes,
    level_resources,
    resource_links,
    resource_steps,
    topic_levels,
)
from app.roadmap_map.models import PathLink, PathProfile, TopicLink, TopicProfile
from app.roadmap_map.schemas import (
    DepthName,
    DepthPosition,
    LevelOut,
    MapNode,
    Neighbour,
    PathLinkOut,
    PathMap,
    ResourceLinkOut,
    ResourceOut,
    TopicDetail,
)
from app.roadmaps.models import Path, Topic
from app.roadmaps.schemas import Hours, Owner
from app.trainers.models import Trainer

logger = logging.getLogger(__name__)


def get_path_map(session: Session, slug: str, depth: int | None = None) -> PathMap | None:
    """The map of a live path, or None; decides visibility, order and null-safe fields.

    Only `live` paths open (a draft, a coming-soon path and an unknown slug are all None, so
    nothing leaks about existence). Nodes come in route order (step, then position); a node
    without a `topic_profile` row has null coordinates and description, and the frontend lays
    it out. Links with a stored url that fails the https check are dropped and logged by path
    slug. Five queries plus the level count, whatever the number of topics.

    With `depth` (1..3) only the topics on the map at that depth come back, their trail with
    hidden topics bypassed and their position for that depth; without it every topic comes back
    with the stored trail and base positions (design: depth-maps).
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
    nodes = _nodes(session, _topics(session, path.id), depth)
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
        owner=_owner(path.owner) if path.owner.listed else None,
        last_reviewed_on=last_reviewed_on,
        links=_links(session, path),
        topic_count=sum(1 for node in nodes if node.kind == "topic"),
        nodes=nodes,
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


def _nodes(
    session: Session, topics: list[tuple[Topic, TopicProfile | None]], depth: int | None
) -> list[MapNode]:
    """Map nodes in route order. `topics` is every node of the path; with `depth` the ones that
    appear from a deeper depth are left out and the rest get that depth's trail and position."""
    ids = [topic.id for topic, _ in topics]
    slug_of = {topic.id: topic.slug for topic, _ in topics}
    after: dict[str, list[str]] = {topic.slug: [] for topic, _ in topics}
    for link in session.scalars(select(TopicLink).where(TopicLink.topic_id.in_(ids))):
        after[slug_of[link.topic_id]].append(slug_of[link.after_topic_id])
    order = [topic.slug for topic, _ in topics]
    rank = {slug: index for index, slug in enumerate(order)}
    hidden = {t.slug for t, _ in topics if depth is not None and t.from_depth > depth}
    stored = {slug: sorted(parents, key=rank.__getitem__) for slug, parents in after.items()}
    trail = bypass_hidden(order, stored, hidden)
    levels = level_counts(session, ids)
    overrides = depth_positions(session, ids)
    return [
        _node(topic, profile, overrides.get(topic.id, []), depth, levels, trail)
        for topic, profile in topics
        if topic.slug not in hidden
    ]


def _node(
    topic: Topic,
    profile: TopicProfile | None,
    overrides: list[DepthPosition],
    depth: int | None,
    levels: dict[int, int],
    trail: dict[str, tuple[str, ...]],
) -> MapNode:
    """One map node with its position at `depth` and its trail at that depth."""
    base = (profile.map_x, profile.map_y) if profile else None
    at = position_at(base, overrides, depth)
    return MapNode(
        slug=topic.slug,
        kind=topic.kind,
        title=Localized(ar=topic.title_ar, en=topic.title_en),
        short_title=Localized(ar=topic.short_title_ar, en=topic.short_title_en),
        description=_description(profile),
        step=topic.step,
        step_position=topic.step_position,
        map_x=at[0],
        map_y=at[1],
        available_levels=levels.get(topic.id, 0),
        comes_after=list(trail[topic.slug]),
        from_depth=topic.from_depth,
        positions=overrides,
    )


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


class TopicMissing:
    """The path is live but has no topic with the slug (distinct from an unopened path)."""


DEPTH_NAMES: tuple[DepthName, ...] = ("essentials", "practitioner", "mastery")


def get_topic_detail(
    session: Session, path_slug: str, topic_slug: str
) -> TopicDetail | TopicMissing | None:
    """The topic panel's content, `TopicMissing` for an unknown topic, None for an unopened path.

    Only `live` paths open, as for the map. A fork or milestone has no levels. A fixed number
    of statements (one per table) whatever the number of levels and resources.
    """
    path_id = session.scalar(select(Path.id).where(Path.slug == path_slug, Path.status == "live"))
    if path_id is None:
        return None
    row = session.execute(
        select(Topic, TopicProfile)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path_id, Topic.slug == topic_slug)
    ).one_or_none()
    if row is None:
        return TopicMissing()
    topic, profile = row
    return TopicDetail(
        slug=topic.slug,
        kind=topic.kind,
        title=Localized(ar=topic.title_ar, en=topic.title_en),
        description=_description(profile),
        comes_after=_neighbours(session, topic, after=True),
        leads_to=_neighbours(session, topic, after=False),
        levels=_levels(session, topic),
    )


def _neighbours(session: Session, topic: Topic, *, after: bool) -> list[Neighbour]:
    """The nodes this topic comes after (`after`) or leads to, in map order."""
    near, far = (
        (TopicLink.after_topic_id, TopicLink.topic_id)
        if after
        else (TopicLink.topic_id, TopicLink.after_topic_id)
    )
    rows = session.scalars(
        select(Topic)
        .join(TopicLink, near == Topic.id)
        .where(far == topic.id)
        .order_by(Topic.step, Topic.step_position)
    )
    return [Neighbour(slug=n.slug, title=Localized(ar=n.title_ar, en=n.title_en)) for n in rows]


def _levels(session: Session, topic: Topic) -> list[LevelOut]:
    """The topic's levels in depth order with outcomes, checklist and resources."""
    levels = topic_levels(session, topic.id)
    if not levels:
        return []
    level_ids = [level.id for level in levels]
    outcomes = level_outcomes(session, level_ids)
    checklists = level_checklists(session, level_ids)
    resources = _resources(session, topic, level_ids)
    return [
        LevelOut(
            depth=DEPTH_NAMES[level.depth - 1],
            summary=Localized(ar=level.summary_ar, en=level.summary_en),
            hours=level.hours,
            outcomes=outcomes.get(level.id, []),
            checklist=checklists.get(level.id, []),
            resources=resources.get(level.id, []),
        )
        for level in levels
    ]


def _resources(
    session: Session, topic: Topic, level_ids: list[int]
) -> dict[int, list[ResourceOut]]:
    """Resources per level id, in position order, with their steps and links."""
    rows = level_resources(session, level_ids)
    ids = [r.id for r in rows]
    steps = resource_steps(session, ids) if ids else {}
    links: dict[int, list[ResourceLinkOut]] = {}
    for link in resource_links(session, ids) if ids else []:
        url = _safe_url(link.url, topic)
        if url is not None:
            label = Localized(ar=link.label_ar, en=link.label_en)
            links.setdefault(link.resource_id, []).append(ResourceLinkOut(label=label, url=url))
    grouped: dict[int, list[ResourceOut]] = {}
    for r in rows:
        grouped.setdefault(r.level_id, []).append(
            ResourceOut(
                kind=r.kind,
                language=r.language,
                title=Localized(ar=r.title_ar, en=r.title_en),
                meta=_optional(r.meta_ar, r.meta_en),
                url=_safe_url(r.url, topic) if r.url is not None else None,
                about=_optional(r.about_ar, r.about_en),
                steps=steps.get(r.id, []),
                links=links.get(r.id, []),
                done_when=_optional(r.done_when_ar, r.done_when_en),
                tip=_optional(r.tip_ar, r.tip_en),
            )
        )
    return grouped


def _optional(ar: str | None, en: str | None) -> Localized | None:
    """A bilingual text, or None unless both languages are stored."""
    return None if ar is None or en is None else Localized(ar=ar, en=en)


def _safe_url(url: str, topic: Topic) -> str | None:
    """The validated https url, or None; an invalid stored url is logged by topic slug only."""
    try:
        return validate_user_url(url)
    except InvalidUserUrlError:
        logger.warning("topic %s has a resource url that is not valid https", topic.slug)
        return None
