"""How many levels each topic has; the topic-panel feature replaces this with the real count."""

from sqlalchemy.orm import Session


def level_counts(session: Session, topic_ids: list[int]) -> dict[int, int]:
    """Levels per topic id; zero for every topic until the `topic_levels` table exists."""
    return {topic_id: 0 for topic_id in topic_ids}
