"""Read and write the levels of one topic (O03 "levels"): the topic editor, put and delete a level.

Every write locks the path, runs in the request's transaction and ends in `touch_path`.
A fixed number of statements reads the three levels whatever the number of resources.
"""

from collections import defaultdict

from sqlalchemy import delete, exists, select, update
from sqlalchemy.orm import Session

from app.contributions.models import OPEN_STATUSES, Contribution
from app.core.errors import ApiError
from app.core.i18n import Localized
from app.live.models import LiveSession
from app.my_roadmap.models import LevelCompletion
from app.path_editor.levels_schemas import (
    LevelBody,
    LevelEdit,
    LevelState,
    ResourceEdit,
    ResourceLinkEdit,
    TopicEditorOut,
)
from app.path_editor.lookup import find_topic, lock_path
from app.path_editor.readiness import COMPLETE_AT, resource_detail_count
from app.path_editor.schemas import ParentRef
from app.path_editor.touch import touch_path
from app.roadmap_map.models import (
    LevelChecklistItem,
    Resource,
    ResourceLink,
    ResourceStep,
    TopicLevel,
    TopicLink,
)
from app.roadmaps.models import Topic

DEPTHS = (1, 2, 3)
LEVEL_NAMES = {1: "essentials", 2: "practitioner", 3: "mastery"}


def _localized(ar: str | None, en: str | None) -> Localized | None:
    """A bilingual optional text; a half-filled pair (impossible through the API) reads as empty."""
    if ar is None or en is None:
        return None
    return Localized(ar=ar, en=en)


def resource_edits(session: Session, level_ids: list[int]) -> dict[int, list[ResourceEdit]]:
    """Resources per level id, in position order, with steps, links and readiness (3 queries)."""
    rows = session.execute(
        select(Resource, resource_detail_count().label("detail_count"))
        .where(Resource.level_id.in_(level_ids))
        .order_by(Resource.level_id, Resource.position)
    ).all()
    ids = [row.Resource.id for row in rows]
    steps: dict[int, list[Localized]] = defaultdict(list)
    for step in session.scalars(
        select(ResourceStep)
        .where(ResourceStep.resource_id.in_(ids))
        .order_by(ResourceStep.resource_id, ResourceStep.position)
    ):
        steps[step.resource_id].append(Localized(ar=step.text_ar, en=step.text_en))
    links: dict[int, list[ResourceLinkEdit]] = defaultdict(list)
    for link in session.scalars(
        select(ResourceLink)
        .where(ResourceLink.resource_id.in_(ids))
        .order_by(ResourceLink.resource_id, ResourceLink.position)
    ):
        label = Localized(ar=link.label_ar, en=link.label_en)
        links[link.resource_id].append(ResourceLinkEdit(label=label, url=link.url))
    grouped: dict[int, list[ResourceEdit]] = defaultdict(list)
    for row in rows:
        resource: Resource = row.Resource
        grouped[resource.level_id].append(
            ResourceEdit(
                id=resource.id,
                kind=resource.kind,
                language=resource.language,
                title=Localized(ar=resource.title_ar, en=resource.title_en),
                meta=_localized(resource.meta_ar, resource.meta_en),
                url=resource.url,
                about=_localized(resource.about_ar, resource.about_en),
                steps=steps[resource.id],
                links=links[resource.id],
                done_when=_localized(resource.done_when_ar, resource.done_when_en),
                tip=_localized(resource.tip_ar, resource.tip_en),
                complete=row.detail_count >= COMPLETE_AT,
                detail_count=row.detail_count,
            )
        )
    return grouped


def _state(offered: bool, resources: list[ResourceEdit]) -> LevelState:
    """design note: level state chip: off, complete with every resource, or needs details."""
    if not offered:
        return "unavailable"
    return "complete" if resources and all(r.complete for r in resources) else "needs_details"


def read_levels(session: Session, topic_id: int) -> list[LevelEdit]:
    """The topic's three depths in order; a depth never offered is an empty `unavailable` one."""
    return read_levels_of(session, [topic_id])[topic_id]


def read_levels_of(session: Session, topic_ids: list[int]) -> dict[int, list[LevelEdit]]:
    """The three depths of every topic in `topic_ids`, a fixed number of statements however many
    topics there are (the AI read tools list a whole path with this)."""
    by_topic: dict[int, dict[int, TopicLevel]] = {topic_id: {} for topic_id in topic_ids}
    for level in session.scalars(select(TopicLevel).where(TopicLevel.topic_id.in_(topic_ids))):
        by_topic[level.topic_id][level.depth] = level
    level_ids = [level.id for levels in by_topic.values() for level in levels.values()]
    checklists: dict[int, list[Localized]] = defaultdict(list)
    for item in session.scalars(
        select(LevelChecklistItem)
        .where(LevelChecklistItem.level_id.in_(level_ids))
        .order_by(LevelChecklistItem.level_id, LevelChecklistItem.position)
    ):
        checklists[item.level_id].append(Localized(ar=item.text_ar, en=item.text_en))
    resources = resource_edits(session, level_ids)
    return {
        topic_id: [
            _level_edit(by_topic[topic_id].get(depth), depth, checklists, resources)
            for depth in DEPTHS
        ]
        for topic_id in topic_ids
    }


def _level_edit(
    level: TopicLevel | None,
    depth: int,
    checklists: dict[int, list[Localized]],
    resources: dict[int, list[ResourceEdit]],
) -> LevelEdit:
    """One depth as the editor shows it; `level` is None when the depth is not offered."""
    if level is None:
        return LevelEdit(
            depth=depth,
            offered=False,
            state="unavailable",
            summary=None,
            hours=None,
            checklist=[],
            resources=[],
        )
    return LevelEdit(
        depth=depth,
        offered=True,
        state=_state(True, resources[level.id]),
        summary=Localized(ar=level.summary_ar, en=level.summary_en),
        hours=level.hours,
        checklist=checklists[level.id],
        resources=resources[level.id],
    )


def read_level(session: Session, topic_id: int, depth: int) -> LevelEdit:
    """One depth of the topic as the editor shows it."""
    return read_levels(session, topic_id)[depth - 1]


def topic_editor(session: Session, path_id: int, topic_slug: str) -> TopicEditorOut:
    """The topic with what it comes after and its three levels (none for a fork or milestone)."""
    topic = find_topic(session, path_id, topic_slug)
    parents = session.execute(
        select(Topic.slug, Topic.title_ar, Topic.title_en)
        .join(TopicLink, TopicLink.after_topic_id == Topic.id)
        .where(TopicLink.topic_id == topic.id)
        .order_by(Topic.step, Topic.step_position)
    ).all()
    return TopicEditorOut(
        slug=topic.slug,
        kind=topic.kind,
        title=Localized(ar=topic.title_ar, en=topic.title_en),
        comes_after=[
            ParentRef(slug=p.slug, title=Localized(ar=p.title_ar, en=p.title_en)) for p in parents
        ],
        levels=read_levels(session, topic.id) if topic.kind == "topic" else [],
    )


def _topic_with_levels(session: Session, path_id: int, topic_slug: str) -> Topic:
    """The topic, locked path first; 422 `no_levels` for a fork or milestone."""
    lock_path(session, path_id)
    topic = find_topic(session, path_id, topic_slug)
    if topic.kind != "topic":
        raise ApiError(422, "no_levels", "A fork or milestone has no levels.")
    return topic


def _level_row(session: Session, topic_id: int, depth: int) -> TopicLevel | None:
    return session.scalar(
        select(TopicLevel).where(TopicLevel.topic_id == topic_id, TopicLevel.depth == depth)
    )


def put_level(
    session: Session, path_id: int, topic_slug: str, depth: int, body: LevelBody
) -> LevelEdit:
    """Offer the level or update it; the checklist is replaced, outcomes and resources stay.

    design note: levels are a prefix (depth d needs d-1), so a gap is 409 `level_order`.
    """
    topic = _topic_with_levels(session, path_id, topic_slug)
    level = _level_row(session, topic.id, depth)
    if level is None:
        if depth > 1 and _level_row(session, topic.id, depth - 1) is None:
            raise ApiError(409, "level_order", "Offer the level before this one first.")
        level = TopicLevel(topic_id=topic.id, depth=depth)
        session.add(level)
    level.summary_ar, level.summary_en = body.summary.ar, body.summary.en
    level.hours = body.hours
    session.flush()
    session.execute(delete(LevelChecklistItem).where(LevelChecklistItem.level_id == level.id))
    session.add_all(
        LevelChecklistItem(level_id=level.id, position=position, text_ar=t.ar, text_en=t.en)
        for position, t in enumerate(body.checklist, start=1)
    )
    session.flush()
    touch_path(session, path_id)
    return read_level(session, topic.id, depth)


def delete_level(session: Session, path_id: int, topic_slug: str, depth: int) -> None:
    """Turn a level off; it takes its checklist, outcomes and resources with it.

    Refused with 409 `level_order` while a deeper level exists and 409 `level_has_progress`
    while a learner has completed it, and 409 `level_has_contributions` while an open contribution
    targets it (same guards as a topic delete). Live sessions about the
    level keep their topic and lose the level.
    """
    topic = _topic_with_levels(session, path_id, topic_slug)
    level = _level_row(session, topic.id, depth)
    if level is None:
        raise ApiError(404, "level_not_found", "This level is not offered.")
    if _level_row(session, topic.id, depth + 1) is not None:
        raise ApiError(409, "level_order", "Turn off the deeper level first.")
    if session.scalar(
        select(exists().where(LevelCompletion.topic_id == topic.id, LevelCompletion.depth == depth))
    ):
        raise ApiError(409, "level_has_progress", "Learners have completed this level.")
    if session.scalar(
        select(
            exists().where(
                Contribution.topic_id == topic.id,
                Contribution.depth == depth,
                Contribution.status.in_(OPEN_STATUSES),
            )
        )
    ):
        raise ApiError(409, "level_has_contributions", "Students have contributions on this level.")
    session.execute(
        update(LiveSession)
        .where(LiveSession.topic_id == topic.id, LiveSession.level == LEVEL_NAMES[depth])
        .values(level=None)
    )
    session.execute(delete(TopicLevel).where(TopicLevel.id == level.id))
    touch_path(session, path_id)
