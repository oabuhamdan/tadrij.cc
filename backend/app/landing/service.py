"""Landing page rules: stats that show the platform's reach and liveliness."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.landing.schemas import LandingStats
from app.roadmaps.models import Path, Topic


def landing_stats(session: Session) -> LandingStats:
    """Count open paths, stops on them, and their trainers (all distinct and exclusive).

    Definitions:
    - `live_paths`: count of paths with status = 'live'; draft and coming-soon contribute 0
    - `stops`: count of topics of kind 'topic' (excludes fork, milestone) on live paths
    - `trainers`: count of distinct owner_id of live paths

    At most three statements, however many paths exist (design note: n_P01 hero stats).
    """
    live_paths = (
        session.scalar(select(func.count()).select_from(Path).where(Path.status == "live")) or 0
    )

    stops = (
        session.scalar(
            select(func.count())
            .select_from(Topic)
            .join(Path, Topic.path_id == Path.id)
            .where(Path.status == "live", Topic.kind == "topic")
        )
        or 0
    )

    trainers = (
        session.scalar(
            select(func.count(func.distinct(Path.owner_id)))
            .select_from(Path)
            .where(Path.status == "live", Path.owner_id.isnot(None))
        )
        or 0
    )

    return LandingStats(live_paths=live_paths, stops=stops, trainers=trainers)
