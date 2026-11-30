"""Target depth endpoints (design note `n_depth`): `GET`/`PUT /api/me/paths/{slug}/target`."""

import re
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.auth.policies import CurrentAccountDep
from app.core.access import public
from app.core.db import SessionDep
from app.core.errors import ApiError
from app.core.pagination import MAX_OFFSET, PageParams
from app.onboarding import service, targets
from app.onboarding.schemas import (
    GoalList,
    OnboardingForm,
    OnboardingResult,
    OnboardingState,
    TargetForm,
    TargetOut,
)
from app.trainers.models import SLUG_PATTERN

router = APIRouter(tags=["onboarding"])

_SLUG = re.compile(SLUG_PATTERN)
MAX_SLUG_LENGTH = 64
MAX_GOALS = 50


def _live_path_id(session: SessionDep, slug: str) -> int:
    """The id of a live path; a malformed, unknown, draft or coming-soon slug is one 404."""
    path = service.live_path_by_slug(session, slug) if _well_formed(slug) else None
    if path is None:
        raise ApiError(404, "path_not_found", "This path is not open yet or does not exist.")
    return path.id


def _well_formed(slug: str) -> bool:
    """True for 1..64 characters of the slug pattern (the path is not a 422, so one 404 body)."""
    return len(slug) <= MAX_SLUG_LENGTH and bool(_SLUG.fullmatch(slug))


@router.get("/me/paths/{slug}/target")
def get_target(session: SessionDep, account: CurrentAccountDep, slug: str) -> TargetOut:
    """The signed-in account's target depth for a live path (null when none saved)."""
    path_id = _live_path_id(session, slug)
    return TargetOut(depth=targets.get_target(session, account.id, path_id))


@router.put("/me/paths/{slug}/target")
def put_target(
    session: SessionDep, account: CurrentAccountDep, slug: str, form: TargetForm
) -> TargetOut:
    """Save the account's target depth for a live path; repeating it changes nothing."""
    path_id = _live_path_id(session, slug)
    targets.save_target(session, account.id, path_id, form.depth)
    return TargetOut(depth=form.depth)


@router.put("/onboarding")
def put_onboarding(
    session: SessionDep, account: CurrentAccountDep, form: OnboardingForm
) -> OnboardingResult:
    """Save the three answers and the target for the suggested path in one transaction."""
    return service.save_answers(session, account.id, form)


@router.get("/onboarding")
def get_onboarding(session: SessionDep, account: CurrentAccountDep) -> OnboardingState:
    """The signed-in account's saved answers (all null before the first save)."""
    return service.state_of(session, account.id)


@router.get("/onboarding/goals", dependencies=[Depends(public)])
def get_goals(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=MAX_GOALS)] = 24,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> GoalList:
    """The live and coming-soon paths offered as goals in the first question (public)."""
    page = PageParams(limit=limit, offset=offset)
    return service.goal_paths(session, page)
