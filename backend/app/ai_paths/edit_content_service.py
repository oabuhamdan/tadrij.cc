"""Change a path's topics, levels and resources for a model (spec feature 7 `ai-edit-content`).

Each function is the path editor's service (`topics_service`, `levels_service`,
`resources_service`) run for a token: `reach` first (a path outside it is 404 `path_not_found`),
then the editor's own call inside `audited_write`, so a refusal (404, 409, 422) changes nothing and
is audited `rejected`. Every topic, level and resource is looked up inside the path reached, so an
id of another path is a 404 and never touches it. The audit target names what was changed
(`topic:<slug>`, `topic:<slug>/level:<depth>`, `topic:<slug>/level:<depth>/resource:<id>`).
"""

import re

from sqlalchemy.orm import Session

from app.ai_paths import scopes
from app.ai_paths.auth import AiCaller
from app.ai_paths.edit_content_schemas import AiPositionBody, Deleted
from app.path_editor import depth_service, levels_service, resources_service, topics_service
from app.path_editor.levels_schemas import LevelBody, LevelEdit, ResourceBody, ResourceEdit
from app.path_editor.schemas import EditorNode
from app.path_editor.topics_schemas import CreateTopicBody, EditorNodesOut, UpdateTopicBody
from app.trainers.models import SLUG_PATTERN

_SLUG = re.compile(SLUG_PATTERN)


def _topic_target(topic: str) -> str:
    """`topic:<slug>`; a text that is not a slug (a refused call) is never copied to the audit."""
    return f"topic:{topic}" if _SLUG.fullmatch(topic) else "topic:invalid"


def _level_target(topic: str, depth: int) -> str:
    return f"{_topic_target(topic)}/level:{depth}"


def _resource_target(topic: str, depth: int, resource_id: int) -> str:
    return f"{_level_target(topic, depth)}/resource:{resource_id}"


def create_topic(
    session: Session, caller: AiCaller, slug: str, body: CreateTopicBody
) -> EditorNode:
    """Add a topic, fork or milestone after `comes_after`; the target is the new topic's slug."""
    path_id = scopes.reach_for_write(session, caller, "create_topic", slug)
    return scopes.audited_write(
        session,
        caller,
        "create_topic",
        path_id,
        None,
        lambda: topics_service.create_topic(session, path_id, body),
        target_of=lambda node: _topic_target(node.slug),
    )


def update_topic(
    session: Session, caller: AiCaller, slug: str, topic: str, body: UpdateTopicBody
) -> EditorNodesOut:
    """Rename, move (`comes_after`) and/or set `from_depth`; every node comes back."""
    path_id = scopes.reach_for_write(session, caller, "update_topic", slug)
    return scopes.audited_write(
        session,
        caller,
        "update_topic",
        path_id,
        _topic_target(topic),
        lambda: EditorNodesOut(topics=topics_service.rename_or_move(session, path_id, topic, body)),
    )


def delete_topic(session: Session, caller: AiCaller, slug: str, topic: str) -> Deleted:
    """Delete a topic nobody follows, with its levels and resources (the editor's guards apply)."""
    path_id = scopes.reach_for_write(session, caller, "delete_topic", slug)
    target = _topic_target(topic)

    def work() -> Deleted:
        topics_service.delete_topic(session, path_id, topic)
        return Deleted(deleted=target)

    return scopes.audited_write(session, caller, "delete_topic", path_id, target, work)


def put_level(
    session: Session, caller: AiCaller, slug: str, topic: str, depth: int, body: LevelBody
) -> LevelEdit:
    """Offer a level or replace its summary, hours and whole checklist."""
    path_id = scopes.reach_for_write(session, caller, "put_level", slug)
    return scopes.audited_write(
        session,
        caller,
        "put_level",
        path_id,
        _level_target(topic, depth),
        lambda: levels_service.put_level(session, path_id, topic, depth, body),
    )


def delete_level(session: Session, caller: AiCaller, slug: str, topic: str, depth: int) -> Deleted:
    """Turn a level off with its checklist and resources (the editor's guards apply)."""
    path_id = scopes.reach_for_write(session, caller, "delete_level", slug)
    target = _level_target(topic, depth)

    def work() -> Deleted:
        levels_service.delete_level(session, path_id, topic, depth)
        return Deleted(deleted=target)

    return scopes.audited_write(session, caller, "delete_level", path_id, target, work)


def create_resource(
    session: Session, caller: AiCaller, slug: str, topic: str, depth: int, body: ResourceBody
) -> ResourceEdit:
    """Append a resource to an offered level; the target carries the new resource's id."""
    path_id = scopes.reach_for_write(session, caller, "create_resource", slug)
    return scopes.audited_write(
        session,
        caller,
        "create_resource",
        path_id,
        _level_target(topic, depth),
        lambda: resources_service.create_resource(session, path_id, topic, depth, body),
        target_of=lambda made: _resource_target(topic, depth, made.id),
    )


def replace_resource(
    session: Session,
    caller: AiCaller,
    slug: str,
    topic: str,
    depth: int,
    resource_id: int,
    body: ResourceBody,
) -> ResourceEdit:
    """Replace every field, step and link of a resource; its id and place stay."""
    path_id = scopes.reach_for_write(session, caller, "replace_resource", slug)
    return scopes.audited_write(
        session,
        caller,
        "replace_resource",
        path_id,
        _resource_target(topic, depth, resource_id),
        lambda: resources_service.replace_resource(
            session, path_id, topic, depth, resource_id, body
        ),
    )


def delete_resource(
    session: Session, caller: AiCaller, slug: str, topic: str, depth: int, resource_id: int
) -> Deleted:
    """Remove a resource; the later ones move up to close the gap."""
    path_id = scopes.reach_for_write(session, caller, "delete_resource", slug)
    target = _resource_target(topic, depth, resource_id)

    def work() -> Deleted:
        resources_service.delete_resource(session, path_id, topic, depth, resource_id)
        return Deleted(deleted=target)

    return scopes.audited_write(session, caller, "delete_resource", path_id, target, work)


def put_position(
    session: Session, caller: AiCaller, slug: str, topic: str, depth: int, body: AiPositionBody
) -> EditorNode:
    """Draw a topic at (x, y) at one depth, or clear that depth's position (both null): the
    editor's `put_position` and `reset_position`. Target: `topic:<slug>/position:<depth>`."""
    path_id = scopes.reach_for_write(session, caller, "put_position", slug)

    def work() -> EditorNode:
        if body.map_x is None or body.map_y is None:
            return depth_service.reset_position(session, path_id, topic, depth)
        return depth_service.put_position(session, path_id, topic, depth, body.map_x, body.map_y)

    target = f"{_topic_target(topic)}/position:{depth}"
    return scopes.audited_write(session, caller, "put_position", path_id, target, work)
