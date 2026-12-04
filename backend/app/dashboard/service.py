"""Assemble the student's dashboard (design S02) in a fixed number of queries.

Progress rules come from `my_roadmap`; this module only picks what to show.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.i18n import Localized
from app.dashboard import deeper, stops, weekly
from app.dashboard.schemas import (
    Dashboard,
    DashboardTopicRef,
    Deeper,
    Focus,
    NextStep,
    PathRow,
    Stop,
)
from app.live.schemas import LivePathRef
from app.my_live.service import next_registered_session
from app.my_roadmap import service as roadmap
from app.my_roadmap import unlocking
from app.my_roadmap.current_path import current_path_slug
from app.my_roadmap.models import LevelCompletion
from app.onboarding.models import PathTarget
from app.onboarding.schemas import Depth
from app.roadmap_map.models import TopicLevel, TopicProfile
from app.roadmaps.models import Path, Topic

MAX_PATHS = 10  # design S02 "My paths": at most ten rows


@dataclass(frozen=True)
class TopicInfo:
    """Titles of one node, for the strip and the path rows."""

    slug: str
    kind: str
    title: Localized
    short_title: Localized
    description: Localized | None


@dataclass(frozen=True)
class Level:
    """A written level of a topic: its hours and summary."""

    hours: int
    summary: Localized


def dashboard(session: Session, account_id: int) -> Dashboard:
    """The signed-in account's dashboard; an empty focus and paths when it has none."""
    focus_slug = current_path_slug(session, account_id)
    targeted = _targeted_paths(session, account_id)
    focus_path = _focus_path(session, focus_slug, targeted)
    shown = targeted + ([focus_path] if focus_path and focus_path not in targeted else [])
    loaded = {item.path.id: item for item in roadmap.load_many(session, account_id, shown)}
    topics = _topic_infos(session, [p.id for p in shown])
    focus = None
    suggestion = None
    if focus_path is not None:
        focus_state = loaded[focus_path.id]
        levels = _levels(session, focus_state)
        focus = _focus(focus_state, topics[focus_path.id], levels)
        suggestion = _deeper(session, account_id, focus_state, topics[focus_path.id], levels)
    return Dashboard(
        focus=focus,
        paths=[_path_row(loaded[p.id], topics[p.id]) for p in targeted],
        next_session=next_registered_session(session, account_id),
        deeper=suggestion,
        weekly=weekly.weekly_of(session, account_id),
    )


def _targeted_paths(session: Session, account_id: int) -> list[Path]:
    """Live paths with a saved target, latest saved first, at most `MAX_PATHS`."""
    return list(
        session.scalars(
            select(Path)
            .join(PathTarget, PathTarget.path_id == Path.id)
            .where(PathTarget.account_id == account_id, Path.status == "live")
            .order_by(PathTarget.updated_at.desc(), Path.slug)
            .limit(MAX_PATHS)
        )
    )


def _focus_path(session: Session, slug: str | None, targeted: list[Path]) -> Path | None:
    """The path "Continue" works on: reuse a loaded one before querying."""
    if slug is None:
        return None
    known = next((p for p in targeted if p.slug == slug), None)
    return known or session.scalars(select(Path).where(Path.slug == slug)).one()


def _topic_infos(session: Session, path_ids: list[int]) -> dict[int, dict[str, TopicInfo]]:
    """Node titles and descriptions of the given paths, by path id then slug (one query)."""
    result: dict[int, dict[str, TopicInfo]] = {i: {} for i in path_ids}
    rows = session.execute(
        select(Topic, TopicProfile.description_ar, TopicProfile.description_en)
        .outerjoin(TopicProfile, TopicProfile.topic_id == Topic.id)
        .where(Topic.path_id.in_(path_ids))
    )
    for topic, description_ar, description_en in rows:
        description = (
            Localized(ar=description_ar, en=description_en)
            if description_ar and description_en
            else None
        )
        result[topic.path_id][topic.slug] = TopicInfo(
            slug=topic.slug,
            kind=topic.kind,
            title=Localized(ar=topic.title_ar, en=topic.title_en),
            short_title=Localized(ar=topic.short_title_ar, en=topic.short_title_en),
            description=description,
        )
    return result


def _path_ref(path: Path) -> LivePathRef:
    return LivePathRef(slug=path.slug, title=Localized(ar=path.title_ar, en=path.title_en))


def _path_row(state: roadmap.Loaded, infos: dict[str, TopicInfo]) -> PathRow:
    """One "My paths" row from the learner's progress."""
    progress = roadmap.progress_of(state)
    assert state.target is not None  # only paths with a saved target are listed
    return PathRow(
        slug=state.path.slug,
        title=_path_ref(state.path).title,
        target=state.target,
        percent=progress.percent,
        started_topics=sum(1 for depths in state.learner.completed.values() if depths),
        next_title=None if progress.next is None else infos[progress.next.slug].title,
    )


def _levels(session: Session, state: roadmap.Loaded) -> dict[tuple[str, int], Level]:
    """The written levels of the focus path by `(topic slug, depth)` (one query)."""
    slug_of = {topic_id: slug for slug, topic_id in state.topic_ids.items()}
    return {
        (slug_of[row.topic_id], row.depth): Level(
            hours=row.hours, summary=Localized(ar=row.summary_ar, en=row.summary_en)
        )
        for row in session.execute(
            select(
                TopicLevel.topic_id,
                TopicLevel.depth,
                TopicLevel.hours,
                TopicLevel.summary_ar,
                TopicLevel.summary_en,
            ).where(TopicLevel.topic_id.in_(list(slug_of)))
        )
    }


def _focus(
    state: roadmap.Loaded, infos: dict[str, TopicInfo], levels: dict[tuple[str, int], Level]
) -> Focus:
    """The Continue card: progress, next step and the strip of stops."""
    progress = roadmap.progress_of(state)
    following = progress.next
    level = (
        None
        if following is None or following.depth is None
        else levels.get((following.slug, following.depth.number))
    )
    next_step = None
    if following is not None:
        kind = "fork" if infos[following.slug].kind == "fork" else "topic"
        next_step = NextStep(
            slug=following.slug,
            title=infos[following.slug].title,
            kind=kind,
            depth=following.depth,
            hours=None if level is None else level.hours,
        )
    return Focus(
        path=_path_ref(state.path),
        target=progress.target,
        effective_target=progress.effective_target,
        percent=progress.percent,
        next=next_step,
        stops=_stops(state, None if following is None else following.slug, infos),
    )


def _stops(state: roadmap.Loaded, current: str | None, infos: dict[str, TopicInfo]) -> list[Stop]:
    """The strip: route nodes of the chosen branch, windowed around `current`."""
    off_route = unlocking.unchosen_only(state.visible, state.learner.choices)
    route = [node.slug for node in state.visible.nodes if node.slug not in off_route]
    return [
        Stop(
            slug=item.slug,
            title=infos[item.slug].title,
            short_title=infos[item.slug].short_title,
            description=infos[item.slug].description,
            kind=infos[item.slug].kind,
            state=item.state,
            percent=_share_done(state, item.slug) if item.state == "current" else None,
        )
        for item in stops.window(route, current)
    ]


def _share_done(state: roadmap.Loaded, slug: str) -> int | None:
    """Share of the topic's levels up to the target that are done (design: the "60%" mark)."""
    node = state.graph.node(slug)
    assert node is not None
    if node.kind != "topic":
        return None
    cap = min(state.learner.target, node.available_levels)
    if cap == 0:
        return None
    done = sum(1 for d in state.learner.completed.get(slug, frozenset()) if d <= cap)
    return (200 * done + cap) // (2 * cap)


def _deeper(
    session: Session,
    account_id: int,
    state: roadmap.Loaded,
    infos: dict[str, TopicInfo],
    levels: dict[tuple[str, int], Level],
) -> Deeper | None:
    """The "Go deeper?" suggestion for the focus path, or None."""
    slug_of = {topic_id: slug for slug, topic_id in state.topic_ids.items()}
    completions = [
        deeper.Completion(slug_of[row.topic_id], row.depth, row.completed_at)
        for row in session.execute(
            select(
                LevelCompletion.topic_id, LevelCompletion.depth, LevelCompletion.completed_at
            ).where(
                LevelCompletion.account_id == account_id,
                LevelCompletion.topic_id.in_(list(slug_of)),
            )
        )
    ]
    chosen = deeper.choose(completions, set(levels), state.learner.target)
    if chosen is None:
        return None
    slug, depth = chosen
    return Deeper(
        path=_path_ref(state.path),
        topic=DashboardTopicRef(slug=slug, title=infos[slug].title),
        depth=Depth.from_number(depth),
        summary=levels[chosen].summary,
    )
