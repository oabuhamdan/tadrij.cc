"""`GET /api/me/dashboard` and `PUT /api/me/weekly-goal`: the student's home (HTTP only)."""

from fastapi import APIRouter

from app.auth.policies import CurrentAccountDep
from app.core.db import SessionDep
from app.dashboard import service, weekly
from app.dashboard.schemas import Dashboard, Weekly, WeeklyGoalForm

router = APIRouter(tags=["dashboard"])


@router.get("/me/dashboard")
def get_dashboard(session: SessionDep, account: CurrentAccountDep) -> Dashboard:
    """Continue target, my paths, next session and the go-deeper suggestion."""
    return service.dashboard(session, account.id)


@router.put("/me/weekly-goal")
def put_weekly_goal(
    session: SessionDep, account: CurrentAccountDep, form: WeeklyGoalForm
) -> Weekly:
    """Save the session account's weekly goal (2, 4 or 6 hours) and return this week."""
    return weekly.save_goal(session, account.id, form.hours)
