"""Create, rename, move and delete the nodes of a path (O03 "topic map").

Every function runs in the request's transaction and locks the path row first, so two edits
of one path never interleave. Every write ends in `touch_path`.
"""

import re
import unicodedata
from collections import defaultdict

from sqlalchemy import delete, exists, insert, or_, select, text, update
from sqlalchemy.orm import Session

from app.contributions.models import OPEN_STATUSES, Contribution
from app.core.errors import ApiError
from app.live.models import LiveSession
from app.my_roadmap.models import ForkChoice, LevelCompletion
from app.path_editor import layout
from app.path_editor.overview_service import editor_nodes
from app.path_editor.schemas import EditorNode
from app.path_editor.topics_schemas import CreateTopicBody, TopicTitle, UpdateTopicBody
from app.path_editor.touch import touch_path
from app.roadmap_map.models import TopicLink, TopicProfile
from app.roadmaps.models import Path, Topic

STEP_CONSTRAINT = "uq_topics_path_id_step_step_position"
MAX_SHORT_TITLE = 60
MAX_SLUG = 64
SLUG_ROOM = 58  # leaves space for a "-NN" suffix
_NON_SLUG = re.compile(r"[^a-z0-9]+")

_MESSAGES = {
    "would_cycle": "A topic cannot come after itself or after a topic that comes after it.",
    "parent_must_be_topic": "A fork or milestone must come after a topic.",
    "needs_parent": "This node needs a topic to come after.",
    "too_many_topics": "A path has at most 60 nodes.",
    "step_full": "That step has no free place left.",
}


def _refuse(error: layout.LayoutError) -> ApiError:
    return ApiError(422, error.code, _MESSAGES.get(error.code, "The map change is not allowed."))


def slugify(title_en: str, taken: set[str], fallback: str) -> str:
    """A url slug from the English title, unique among `taken`; `fallback` if it has no letters."""
    ascii_title = unicodedata.normalize("NFKD", title_en).encode("ascii", "ignore").decode()
    base = _NON_SLUG.sub("-", ascii_title.lower()).strip("-")[:SLUG_ROOM].strip("-") or fallback
    slug, count = base, 2
    while slug in taken:
        slug = f"{base}-{count}"
        count += 1
    return slug


def short_title(title: str) -> str:
    """The title cut to 60 characters on a word boundary (the design has no field for it)."""
    if len(title) <= MAX_SHORT_TITLE:
        return title
    cut = title[:MAX_SHORT_TITLE]
    if title[MAX_SHORT_TITLE] != " " and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.strip()


def _lock_path(session: Session, path_id: int) -> None:
    session.execute(select(Path.id).where(Path.id == path_id).with_for_update())


def _find(session: Session, path_id: int, slug: str) -> Topic:
    """The node `slug` of this path; 404 `topic_not_found` (never one of another path)."""
    topic = session.scalar(select(Topic).where(Topic.path_id == path_id, Topic.slug == slug))
    if topic is None:
        raise ApiError(404, "topic_not_found", "This topic does not exist.")
    return topic


def _node(session: Session, path_id: int, slug: str) -> EditorNode:
    return next(node for node in editor_nodes(session, path_id) if node.slug == slug)


def create_topic(session: Session, path_id: int, body: CreateTopicBody) -> EditorNode:
    """Add a node under its parent with the layout rules; existing nodes never move."""
    _lock_path(session, path_id)
    rows = session.execute(
        select(Topic.id, Topic.slug, Topic.kind, Topic.step, Topic.step_position).where(
            Topic.path_id == path_id
        )
    ).all()
    if len(rows) >= layout.MAX_NODES:
        raise ApiError(422, "too_many_topics", _MESSAGES["too_many_topics"])
    special = body.kind != "topic"
    parent = _find(session, path_id, body.comes_after) if body.comes_after else None
    if parent is None and (special or rows):
        raise ApiError(422, "needs_parent", _MESSAGES["needs_parent"])
    if parent is not None and special and parent.kind != "topic":
        raise ApiError(422, "parent_must_be_topic", _MESSAGES["parent_must_be_topic"])
    step = layout.step_of(special, [parent.step] if parent else [])
    taken = {row.step_position for row in rows if row.step == step}
    try:
        slot = layout.slot_for_new(special, taken)
    except layout.LayoutError as error:
        raise _refuse(error) from error
    if step > layout.MAX_STEP:
        raise ApiError(422, "too_many_topics", _MESSAGES["too_many_topics"])
    topic = _insert(session, path_id, body, step, slot, {row.slug for row in rows})
    if parent is not None:
        session.add(TopicLink(topic_id=topic.id, after_topic_id=parent.id))
        _add_profile(session, path_id, topic.id, parent.id)
    session.flush()
    touch_path(session, path_id)
    return _node(session, path_id, topic.slug)


def _insert(
    session: Session, path_id: int, body: CreateTopicBody, step: int, slot: int, slugs: set[str]
) -> Topic:
    topic = Topic(
        path_id=path_id,
        slug=slugify(body.title.en, slugs, body.kind),
        kind=body.kind,
        title_ar=body.title.ar,
        title_en=body.title.en,
        short_title_ar=short_title(body.title.ar),
        short_title_en=short_title(body.title.en),
        step=step,
        step_position=slot,
    )
    session.add(topic)
    session.flush()
    return topic


def _add_profile(session: Session, path_id: int, topic_id: int, parent_id: int) -> None:
    """Draw the node beside its parent; no profile when the parent has no coordinates."""
    parent = session.execute(
        select(TopicProfile.map_x, TopicProfile.map_y).where(TopicProfile.topic_id == parent_id)
    ).one_or_none()
    others = session.execute(
        select(TopicProfile.map_x, TopicProfile.map_y)
        .join(Topic, Topic.id == TopicProfile.topic_id)
        .where(Topic.path_id == path_id)
    ).all()
    point = layout.place_new_node(
        (parent.map_x, parent.map_y) if parent else None, [(r.map_x, r.map_y) for r in others]
    )
    if point is not None:
        session.add(TopicProfile(topic_id=topic_id, map_x=point[0], map_y=point[1]))


def rename_or_move(
    session: Session, path_id: int, topic_slug: str, body: UpdateTopicBody
) -> list[EditorNode]:
    """Change the title (the slug stays) and/or replace all parents, then renumber the path."""
    _lock_path(session, path_id)
    topic = _find(session, path_id, topic_slug)
    if body.title is not None:
        _rename(topic, body.title)
    if "comes_after" in body.model_fields_set:
        _move(session, path_id, topic, body.comes_after)
    session.flush()
    touch_path(session, path_id)
    return editor_nodes(session, path_id)


def _rename(topic: Topic, title: TopicTitle) -> None:
    topic.title_ar, topic.title_en = title.ar, title.en
    topic.short_title_ar, topic.short_title_en = short_title(title.ar), short_title(title.en)


def _move(session: Session, path_id: int, topic: Topic, parent_slug: str | None) -> None:
    if parent_slug is None:
        _check_can_be_root(session, path_id, topic)
        new_parents: list[int] = []
    else:
        parent = _find(session, path_id, parent_slug)
        _check_parent(session, path_id, topic, parent)
        new_parents = [parent.id]
    session.execute(delete(TopicLink).where(TopicLink.topic_id == topic.id))
    if new_parents:
        session.execute(insert(TopicLink).values(topic_id=topic.id, after_topic_id=new_parents[0]))
    _renumber(session, path_id)


def _check_can_be_root(session: Session, path_id: int, topic: Topic) -> None:
    if topic.kind != "topic":
        raise ApiError(422, "needs_parent", _MESSAGES["needs_parent"])
    other_root = session.scalar(
        select(
            exists().where(
                Topic.path_id == path_id,
                Topic.id != topic.id,
                ~exists().where(TopicLink.topic_id == Topic.id),
            )
        )
    )
    if other_root:
        raise ApiError(422, "needs_parent", "The path already has a first topic.")


def _check_parent(session: Session, path_id: int, topic: Topic, parent: Topic) -> None:
    children: dict[int, list[int]] = defaultdict(list)
    for child_id, after_id in session.execute(
        select(TopicLink.topic_id, TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id == path_id)
    ):
        children[after_id].append(child_id)
    if parent.id == topic.id or parent.id in layout.descendants(children, topic.id):
        raise ApiError(422, "would_cycle", _MESSAGES["would_cycle"])
    if topic.kind != "topic" and parent.kind != "topic":
        raise ApiError(422, "parent_must_be_topic", _MESSAGES["parent_must_be_topic"])


def _renumber(session: Session, path_id: int) -> None:
    """Recompute step and slot of the whole path inside this transaction.

    The unique (step, slot) constraint is deferred while rows move through each other's
    slots and checked again at the end; a clash would be a bug and surfaces as an error.
    """
    rows = session.execute(
        select(Topic.id, Topic.kind, Topic.step, Topic.step_position).where(
            Topic.path_id == path_id
        )
    ).all()
    parents: dict[int, list[int]] = defaultdict(list)
    for topic_id, after_id in session.execute(
        select(TopicLink.topic_id, TopicLink.after_topic_id)
        .join(Topic, Topic.id == TopicLink.topic_id)
        .where(Topic.path_id == path_id)
    ):
        parents[topic_id].append(after_id)
    nodes = [
        layout.LayoutNode(r.id, r.kind != "topic", tuple(parents[r.id]), r.step, r.step_position)
        for r in rows
    ]
    try:
        slots = layout.assign_slots(nodes)
    except layout.LayoutError as error:
        raise _refuse(error) from error
    session.execute(text(f"SET CONSTRAINTS {STEP_CONSTRAINT} DEFERRED"))
    for node in nodes:
        step, slot = slots[node.id]
        if (step, slot) != (node.step, node.position):
            session.execute(
                update(Topic).where(Topic.id == node.id).values(step=step, step_position=slot)
            )
    session.execute(text(f"SET CONSTRAINTS {STEP_CONSTRAINT} IMMEDIATE"))
    session.expire_all()


def delete_topic(session: Session, path_id: int, topic_slug: str) -> None:
    """Remove a node nobody comes after and no learner has progress or open contributions on.

    Levels, resources and `course_topics` rows (a course drops the topic) cascade; see the README.
    """
    _lock_path(session, path_id)
    topic = _find(session, path_id, topic_slug)
    if session.scalar(select(exists().where(TopicLink.after_topic_id == topic.id))):
        raise ApiError(409, "topic_has_followers", "Remove the topics that come after it first.")
    if _has_learner_progress(session, topic.id):
        raise ApiError(409, "topic_has_progress", "Learners have progress on this topic.")
    if _has_open_contributions(session, topic.id):
        raise ApiError(409, "topic_has_contributions", "Students have contributions on this topic.")
    _detach_live_sessions(session, topic.id)
    session.execute(delete(Topic).where(Topic.id == topic.id))
    _renumber(session, path_id)
    touch_path(session, path_id)


def _detach_live_sessions(session: Session, topic_id: int) -> None:
    """Live sessions about the topic stay on the path without a topic (their level needs one)."""
    session.execute(
        update(LiveSession)
        .where(LiveSession.topic_id == topic_id)
        .values(topic_id=None, level=None)
    )


def _has_open_contributions(session: Session, topic_id: int) -> bool:
    """An in-review, accepted, changes-requested or snoozed contribution is student content that
    the cascade would destroy; declined and duplicate ones may go with the topic."""
    return bool(
        session.scalar(
            select(
                exists().where(
                    Contribution.topic_id == topic_id, Contribution.status.in_(OPEN_STATUSES)
                )
            )
        )
    )


def _has_learner_progress(session: Session, topic_id: int) -> bool:
    """A level completion or a fork choice that names the topic would be lost with it
    (item 7 tables; the spec's Deferred note asks for this guard)."""
    completed = exists().where(LevelCompletion.topic_id == topic_id)
    chosen = exists().where(
        or_(ForkChoice.fork_topic_id == topic_id, ForkChoice.chosen_topic_id == topic_id)
    )
    return bool(session.scalar(select(completed | chosen)))
