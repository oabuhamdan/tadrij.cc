"""Owner API of the review queue (O06): the contributions waiting for the path's owner."""

from typing import Annotated, Any

from fastapi import APIRouter, Path, Query

from app.auth.policies import CurrentAccountDep
from app.core import clock
from app.core.db import SessionDep
from app.core.errors import ApiErrorBody
from app.core.pagination import MAX_OFFSET
from app.path_editor.policy import EditablePathDep
from app.review import decisions, queue
from app.review.schemas import DecisionIn, ReviewItem, ReviewQueue, Tab

router = APIRouter(tags=["review"])

MAX_LIMIT = 50
ContributionId = Annotated[int, Path(ge=1, le=2_147_483_647)]
NOT_ALLOWED: dict[int | str, dict[str, Any]] = {
    403: {"model": ApiErrorBody, "description": "forbidden"},
    404: {"model": ApiErrorBody, "description": "path_not_found (admin only)"},
}


@router.get("/owner/paths/{slug}/review", responses=NOT_ALLOWED)
def get_review_queue(
    session: SessionDep,
    path: EditablePathDep,
    account: CurrentAccountDep,
    tab: Annotated[Tab, Query()] = "waiting",
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = MAX_LIMIT,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> ReviewQueue:
    """One tab of the path's contributions, oldest waiting first, with counts and history."""
    return queue.review_queue(session, path.id, tab, limit, offset, account.id, clock.now())


DECISION_ERRORS: dict[int | str, dict[str, Any]] = {
    **NOT_ALLOWED,
    409: {"model": ApiErrorBody, "description": "not_waiting or not_undoable"},
}


@router.post("/owner/paths/{slug}/review/{contribution_id}/decision", responses=DECISION_ERRORS)
def decide(
    contribution_id: ContributionId,
    form: DecisionIn,
    session: SessionDep,
    path: EditablePathDep,
    account: CurrentAccountDep,
) -> ReviewItem:
    """Answer one waiting contribution (accept, ask for changes, duplicate, snooze, decline)."""
    now = clock.now()
    decisions.decide(session, path.id, contribution_id, account.id, form, now)
    return queue.item_for(session, path.id, contribution_id, account.id, now)


@router.post("/owner/paths/{slug}/review/{contribution_id}/undo", responses=DECISION_ERRORS)
def undo(
    contribution_id: ContributionId,
    session: SessionDep,
    path: EditablePathDep,
    account: CurrentAccountDep,
) -> ReviewItem:
    """Take back the caller's own last decision within 30 seconds."""
    now = clock.now()
    decisions.undo(session, path.id, contribution_id, account.id, now)
    return queue.item_for(session, path.id, contribution_id, account.id, now)
