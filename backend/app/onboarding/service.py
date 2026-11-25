"""Onboarding rules shared by the routes of this feature."""

import logging

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import clock
from app.onboarding import targets
from app.onboarding.models import OnboardingAnswer
from app.onboarding.schemas import (
    Depth,
    Experience,
    Goal,
    OnboardingForm,
    OnboardingResult,
    OnboardingState,
    Suggestion,
)
from app.roadmaps.models import Path

logger = logging.getLogger(__name__)

# design note n_S01 and spec "Feature 2": the goals that have a live path today.
GOAL_PATHS: dict[Goal, str] = {Goal.web: "web-development", Goal.data: "data-analysis"}


def live_path_by_slug(session: Session, slug: str) -> Path | None:
    """The path with this slug when it is live; a draft, coming-soon or unknown slug is None,
    so nothing leaks about existence (as the map)."""
    return session.scalars(
        select(Path).where(Path.slug == slug, Path.status == "live")
    ).one_or_none()


def _first_live_path(session: Session) -> Path | None:
    """The first live path by `(display_order, slug)`."""
    return session.scalars(
        select(Path).where(Path.status == "live").order_by(Path.display_order, Path.slug).limit(1)
    ).one_or_none()


def suggest_path(
    session: Session, goal: Goal | None, carried_slug: str | None
) -> tuple[Path, bool] | None:
    """Choose the suggested path and whether it matches what the person asked for.

    Order (note `n_S01`, spec "Feature 2"): a carried live path; the live path of the goal; the
    first live path for "not sure" or no goal; for a goal without a live path (mobile, ui, cloud)
    the first live path, unmatched. None when no path is live. At most 3 queries.
    """
    carried = live_path_by_slug(session, carried_slug) if carried_slug else None
    if carried is not None:
        return carried, True
    goal_slug = GOAL_PATHS.get(goal) if goal else None
    goal_path = live_path_by_slug(session, goal_slug) if goal_slug else None
    if goal_path is not None:
        return goal_path, True
    first = _first_live_path(session)
    if first is None:
        return None
    return first, goal in (None, Goal.unsure)


def save_answers(session: Session, account_id: int, form: OnboardingForm) -> OnboardingResult:
    """Store the answers and the target for the suggested path in the caller's transaction.

    A skipped depth question (`depth` null) counts as Essentials (note `n_S01`).
    """
    depth = form.depth or Depth.essentials
    found = suggest_path(session, form.goal, form.path)
    path = found[0] if found else None
    now = clock.now()
    values = {
        "goal": form.goal.value if form.goal else None,
        "experience": form.experience.value if form.experience else None,
        "depth": depth.number,
        "skipped": form.depth is None,
        "path_id": path.id if path else None,
        "updated_at": now,
    }
    session.execute(
        insert(OnboardingAnswer)
        .values(account_id=account_id, completed_at=now, **values)
        .on_conflict_do_update(index_elements=["account_id"], set_=values)
    )
    if path is not None:
        targets.save_target(session, account_id, path.id, depth)
    matched = bool(found and found[1])
    logger.info(
        "onboarding.saved account_id=%s skipped=%s matched=%s",
        account_id,
        form.depth is None,
        matched,
    )
    suggestion = None
    if path is not None:
        title = {"ar": path.title_ar, "en": path.title_en}
        suggestion = Suggestion.model_validate(
            {"slug": path.slug, "title": title, "matched": matched}
        )
    return OnboardingResult(depth=depth, suggestion=suggestion)


def state_of(session: Session, account_id: int) -> OnboardingState:
    """What the account answered, for prefilling a revisit; all null before the first save."""
    row = session.get(OnboardingAnswer, account_id)
    if row is None:
        return OnboardingState(
            completed=False, goal=None, experience=None, depth=None, skipped=False, path=None
        )
    path = session.get(Path, row.path_id) if row.path_id else None
    return OnboardingState(
        completed=True,
        goal=Goal(row.goal) if row.goal else None,
        experience=Experience(row.experience) if row.experience else None,
        depth=None if row.skipped else Depth.from_number(row.depth),
        skipped=row.skipped,
        path=path.slug if path else None,
    )
