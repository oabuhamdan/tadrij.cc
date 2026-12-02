"""Shapes of the progress-card endpoints. The public card has no email, id, last name or date."""

from pydantic import BaseModel, ConfigDict, Field

from app.core.i18n import Localized
from app.fields.schemas import FieldRef
from app.onboarding.schemas import Depth


class ShareState(BaseModel):
    """What the learner's share control shows: whether the card is on, its link, and the live
    level reached and percent."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    url: str | None
    reached_depth: Depth | None
    percent: int = Field(ge=0, le=100)


class CardPath(BaseModel):
    """The path a card is about."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized


class PublicCard(BaseModel):
    """A card as a visitor sees it: first name, path, field, level reached (or null) and percent."""

    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=40)
    path: CardPath
    field: FieldRef
    reached_depth: Depth | None
    percent: int = Field(ge=0, le=100)
