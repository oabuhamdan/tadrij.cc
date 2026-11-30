"""Trainer directory endpoint: `GET /api/trainers` (public, read only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.access import public
from app.core.db import SessionDep
from app.core.pagination import Page, PageParams
from app.trainers import profile_service, service
from app.trainers.models import SLUG_PATTERN
from app.trainers.schemas import TrainerCard, TrainerProfile

router = APIRouter(tags=["trainers"], dependencies=[Depends(public)])


@router.get("/trainers")
def list_trainers(
    session: SessionDep,
    page: Annotated[PageParams, Depends()],
    field: Annotated[str | None, Query(min_length=1, max_length=64, pattern=SLUG_PATTERN)] = None,
) -> Page[TrainerCard]:
    """The trainers, optionally of one field, in display order, paginated."""
    return service.list_trainer_cards(session, field, page)


@router.get("/trainers/{slug}")
def get_trainer(session: SessionDep, slug: str) -> TrainerProfile:
    """One trainer's profile; an unknown or malformed slug is 404 `trainer_not_found`."""
    return profile_service.get_trainer_profile(session, slug)
