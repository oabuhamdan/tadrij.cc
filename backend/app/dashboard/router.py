"""`GET /api/me/dashboard`: the signed-in student's home (HTTP only)."""

from fastapi import APIRouter

from app.auth.policies import CurrentAccountDep
from app.core.db import SessionDep
from app.dashboard import service
from app.dashboard.schemas import Dashboard

router = APIRouter(tags=["dashboard"])


@router.get("/me/dashboard")
def get_dashboard(session: SessionDep, account: CurrentAccountDep) -> Dashboard:
    """Continue target, my paths, next session and the go-deeper suggestion."""
    return service.dashboard(session, account.id)
