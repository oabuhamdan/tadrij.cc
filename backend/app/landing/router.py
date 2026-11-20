"""Landing page endpoint: `GET /api/landing/stats` (public, read only)."""

from fastapi import APIRouter, Depends

from app.core.access import public
from app.core.db import SessionDep
from app.landing import service
from app.landing.schemas import LandingStats

router = APIRouter(tags=["landing"], dependencies=[Depends(public)])


@router.get("/landing/stats")
def landing_stats(session: SessionDep) -> LandingStats:
    """Public platform stats: open paths, stops on them, trainers curating them."""
    return service.landing_stats(session)
