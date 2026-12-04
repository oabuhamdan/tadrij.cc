"""Per-depth node positions: the overrides a node has and the position that applies at a depth."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.roadmap_map.models import TopicDepthPosition
from app.roadmap_map.schemas import DepthPosition


def depth_positions(session: Session, topic_ids: list[int]) -> dict[int, list[DepthPosition]]:
    """Each node's per-depth position overrides in depth order, in one query."""
    found: dict[int, list[DepthPosition]] = {}
    rows = session.scalars(
        select(TopicDepthPosition)
        .where(TopicDepthPosition.topic_id.in_(topic_ids))
        .order_by(TopicDepthPosition.topic_id, TopicDepthPosition.depth)
    )
    for row in rows:
        found.setdefault(row.topic_id, []).append(
            DepthPosition(depth=row.depth, map_x=row.map_x, map_y=row.map_y)
        )
    return found


def position_at(
    base: tuple[int, int] | None, overrides: list[DepthPosition], depth: int | None
) -> tuple[int | None, int | None]:
    """The node's position at `depth` (its override, else the base); the base without a depth."""
    for override in overrides:
        if override.depth == depth:
            return override.map_x, override.map_y
    return base if base is not None else (None, None)
