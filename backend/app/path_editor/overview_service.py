"""The editor's overview and the publish action (spec "Feature 1", ADR 0008)."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased

from app.core import clock
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.path_editor import readiness
from app.path_editor.schemas import (
    EditorNode,
    EditorOverview,
    EditorStats,
    ParentRef,
    PublishResult,
)
from app.roadmap_map.depth_positions import depth_positions
from app.roadmap_map.levels import level_counts
from app.roadmap_map.models import PathLink, PathProfile, TopicLink, TopicProfile
from app.roadmap_map.schemas import PathLinkOut
from app.roadmaps.models import Path, Topic


def get_overview(session: Session, path_id: int) -> EditorOverview:
    """The path's header facts, counts, links and nodes; a fixed number of queries."""
    path, last_reviewed_on, published_at = session.execute(
        select(Path, PathProfile.last_reviewed_on, PathProfile.published_at)
        .outerjoin(PathProfile, PathProfile.path_id == Path.id)
        .where(Path.id == path_id)
    ).one()
    numbers = readiness.readiness(session, path_id)
    return EditorOverview(
        slug=path.slug,
        title=Localized(ar=path.title_ar, en=path.title_en),
        status=path.status,
        last_published_on=last_reviewed_on,
        has_unpublished_changes=published_at is None or path.updated_at > published_at,
        readiness_percent=numbers.percent,
        stats=EditorStats(
            topics=numbers.topics,
            resources=numbers.resources,
            unavailable_levels=numbers.unavailable_levels,
            resources_missing_details=numbers.resources_missing_details,
        ),
        links=_links(session, path_id),
        topics=editor_nodes(session, path_id),
    )


def _links(session: Session, path_id: int) -> list[PathLinkOut]:
    rows = session.scalars(
        select(PathLink).where(PathLink.path_id == path_id).order_by(PathLink.position)
    )
    return [
        PathLinkOut(
            kind=row.kind,
            label=Localized(ar=row.label_ar, en=row.label_en),
            url=row.url,
        )
        for row in rows
    ]


def editor_nodes(session: Session, path_id: int) -> list[EditorNode]:
    """Every node of the path in route order (step, position) with its parents; 5 queries."""
    topics = session.execute(
        select(Topic, TopicProfile.map_x, TopicProfile.map_y)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id == path_id)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    parent = aliased(Topic)
    parent_rows = session.execute(
        select(TopicLink.topic_id, parent)
        .join(parent, parent.id == TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id == path_id)
        .order_by(parent.step, parent.step_position)
    )
    parents: dict[int, list[ParentRef]] = {}
    for topic_id, row in parent_rows:
        parents.setdefault(topic_id, []).append(
            ParentRef(slug=row.slug, title=Localized(ar=row.title_ar, en=row.title_en))
        )
    ids = [topic.id for topic, _, _ in topics]
    levels = level_counts(session, ids)
    overrides = depth_positions(session, ids)
    return [
        EditorNode(
            slug=topic.slug,
            kind=topic.kind,
            title=Localized(ar=topic.title_ar, en=topic.title_en),
            comes_after=parents.get(topic.id, []),
            levels_available=levels.get(topic.id, 0),
            map_x=map_x,
            map_y=map_y,
            from_depth=topic.from_depth,
            positions=overrides.get(topic.id, []),
        )
        for topic, map_x, map_y in topics
    ]


def publish(session: Session, path_id: int) -> PublishResult:
    """Stamp the publish instant and the review date (today); 409 `path_not_live` otherwise.

    Idempotent: publishing again only moves the stamps to the present, never before the last
    edit. It does not touch `paths.updated_at`, so the chip reads "Published" afterwards.
    """
    status, updated_at = session.execute(
        select(Path.status, Path.updated_at).where(Path.id == path_id)
    ).one()
    if status != "live":
        raise ApiError(409, "path_not_live", "Only a live path can be published.")
    today = clock.today()
    values = {"published_at": max(clock.now(), updated_at), "last_reviewed_on": today}
    session.execute(
        insert(PathProfile)
        .values(path_id=path_id, **values)
        .on_conflict_do_update(index_elements=[PathProfile.path_id], set_=values)
    )
    return PublishResult(last_published_on=today)
