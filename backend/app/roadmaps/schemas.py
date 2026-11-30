"""Response shapes of the catalogue: one `PathCard` per path, never ids or timestamps."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.core.i18n import Localized
from app.fields.schemas import FieldRef

Audience = Literal["beginner", "intermediate", "advanced"]
CoverKind = Literal["web", "js", "git", "react", "node", "sql", "python", "bi", "mobile", "deploy"]
Portrait = Literal[
    "p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11", "p12"
]


class Hours(BaseModel):
    """The owner's estimate of the time per depth, in hours."""

    model_config = ConfigDict(extra="forbid")

    essentials: int
    practitioner: int
    mastery: int


class Owner(BaseModel):
    """The trainer who curates a path, as the card shows them."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    name: Localized
    portrait: Portrait | None
    photo_url: str | None


class StopTopic(BaseModel):
    """One topic on a step, named by its compact title."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    short_title: Localized


class Step(BaseModel):
    """A step on the way: one topic, or the alternatives after a fork."""

    model_config = ConfigDict(extra="forbid")

    topics: list[StopTopic]


class PathCard(BaseModel):
    """One path in the catalogue; coming soon, `audience`, `hours`, `owner` are null, no stops."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    summary: Localized
    status: Literal["live", "coming_soon"]
    field: FieldRef
    audience: Audience | None
    cover_kind: CoverKind
    hours: Hours | None
    owner: Owner | None
    stop_count: int
    steps: list[Step]
