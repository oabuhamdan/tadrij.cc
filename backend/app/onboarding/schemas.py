"""Shapes of the target-depth endpoints; `Depth` is the shared name of a level of depth."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.core.i18n import Localized
from app.trainers.models import SLUG_PATTERN


class Depth(StrEnum):
    """How deep a learner goes in each topic (CONTEXT.md "Level and Depth"), as numbered in
    `topic_levels.depth`."""

    essentials = "essentials"
    practitioner = "practitioner"
    mastery = "mastery"

    @property
    def number(self) -> int:
        """1 for Essentials, 2 for Practitioner, 3 for Mastery."""
        return list(Depth).index(self) + 1

    @classmethod
    def from_number(cls, number: int) -> "Depth":
        """The depth stored as 1..3; raises `ValueError` for anything else."""
        if not 1 <= number <= len(cls):
            raise ValueError(f"depth number out of range: {number}")
        return list(cls)[number - 1]


class TargetForm(BaseModel):
    """Body of `PUT /api/me/paths/{slug}/target`: the depth is required and a closed enum."""

    model_config = ConfigDict(extra="forbid")

    depth: Depth


class TargetOut(BaseModel):
    """The saved target depth, null when the account never chose one for the path."""

    model_config = ConfigDict(extra="forbid")

    depth: Depth | None


class Goal(StrEnum):
    """What the person wants to become or learn (design screen S01, first question)."""

    web = "web"
    data = "data"
    mobile = "mobile"
    ui = "ui"
    cloud = "cloud"
    unsure = "unsure"


class Experience(StrEnum):
    """How experienced the person is now (design screen S01, second question)."""

    beginner = "beginner"
    some = "some"
    intermediate = "intermediate"


class OnboardingForm(BaseModel):
    """Body of `PUT /api/onboarding`; every answer is optional because each question can be
    skipped (note `n_S01`). `depth` null means skipped; `path` is a carried path slug."""

    model_config = ConfigDict(extra="forbid")

    goal: Goal | None = None
    experience: Experience | None = None
    depth: Depth | None = None
    path: str | None = Field(default=None, min_length=1, max_length=64, pattern=SLUG_PATTERN)


class Suggestion(BaseModel):
    """The path onboarding suggests; `matched` is false when the goal has no live path yet."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    title: Localized
    matched: bool


class OnboardingResult(BaseModel):
    """Answer of `PUT /api/onboarding`: the effective depth and the suggestion (null when no
    path is live)."""

    model_config = ConfigDict(extra="forbid")

    depth: Depth
    suggestion: Suggestion | None


class OnboardingState(BaseModel):
    """Answer of `GET /api/onboarding`, used to prefill a revisit; no ids or timestamps."""

    model_config = ConfigDict(extra="forbid")

    completed: bool
    goal: Goal | None
    experience: Experience | None
    depth: Depth | None
    skipped: bool
    path: str | None
