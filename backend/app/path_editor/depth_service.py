"""What differs per depth in the editor: where a topic first appears and its per-depth position.

Both are optional and default to "the same map at every depth" (spec depth-maps). Every write
locks the path first and ends in `touch_path`, like the other topic writes.
"""

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.path_editor.lookup import find_topic, lock_path
from app.path_editor.overview_service import editor_nodes
from app.path_editor.schemas import EditorNode
from app.path_editor.touch import touch_path
from app.roadmap_map.models import TopicDepthPosition
from app.roadmaps.models import Topic


def set_from_depth(topic: Topic, from_depth: int) -> None:
    """Make a topic appear from this depth; forks and milestones always appear (422)."""
    if topic.kind != "topic" and from_depth != 1:
        raise ApiError(
            422, "from_depth_topics_only", "Only a topic can appear from a deeper depth."
        )
    topic.from_depth = from_depth


def put_position(
    session: Session, path_id: int, topic_slug: str, depth: int, map_x: int, map_y: int
) -> EditorNode:
    """Draw the node at (x, y) at one depth, replacing an earlier override of that depth."""
    lock_path(session, path_id)
    topic = find_topic(session, path_id, topic_slug)
    values = {"map_x": map_x, "map_y": map_y}
    session.execute(
        insert(TopicDepthPosition)
        .values(topic_id=topic.id, depth=depth, **values)
        .on_conflict_do_update(index_elements=["topic_id", "depth"], set_=values)
    )
    touch_path(session, path_id)
    return _node(session, path_id, topic_slug)


def reset_position(session: Session, path_id: int, topic_slug: str, depth: int) -> EditorNode:
    """Remove the depth's override so the base position applies again (a no-op without one)."""
    lock_path(session, path_id)
    topic = find_topic(session, path_id, topic_slug)
    deleted = session.execute(
        delete(TopicDepthPosition)
        .where(TopicDepthPosition.topic_id == topic.id, TopicDepthPosition.depth == depth)
        .returning(TopicDepthPosition.topic_id)
    ).first()
    if deleted is not None:
        touch_path(session, path_id)
    return _node(session, path_id, topic_slug)


def _node(session: Session, path_id: int, slug: str) -> EditorNode:
    return next(node for node in editor_nodes(session, path_id) if node.slug == slug)
