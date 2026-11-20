"""Trainer directory endpoint: `GET /api/trainers` (public, read only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.trainers import service
from app.trainers.schemas import Specialty, TrainerCard

router = APIRouter(tags=["trainers"], dependencies=[Depends(public)])


@router.get("/trainers")
def list_trainers(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    specialty: Annotated[Specialty | None, Query()] = None,
) -> Page[TrainerCard]:
    """The trainers, optionally of one specialty, in display order, paginated."""
    return service.list_trainer_cards(session, specialty, page)
