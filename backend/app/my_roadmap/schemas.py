"""Shapes of the progress endpoints; no ids, timestamps or emails leave the server."""

from pydantic import BaseModel, ConfigDict, Field

from app.my_roadmap.unlocking import State
from app.onboarding.schemas import Depth
from app.trainers.models import SLUG_PATTERN


class NodeProgress(BaseModel):
    """One node as this learner sees it; `counted` says it counts toward the percent and
    `hidden` that the topic appears only from a deeper depth than the target (depth-maps)."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    state: State
    completed_depths: list[Depth]
    counted: bool
    hidden: bool


class ForkProgress(BaseModel):
    """A fork, the branch heads (map order) and the head chosen (null before a choice)."""

    model_config = ConfigDict(extra="forbid")

    fork: str
    chosen: str | None
    branches: list[str]


class ContinueTarget(BaseModel):
    """Where "Continue" leads; `depth` is null for a fork."""

    model_config = ConfigDict(extra="forbid")

    slug: str
    depth: Depth | None


class Progress(BaseModel):
    """A learner's progress on one path (design notes `n_depth`, `n_unlock`)."""

    model_config = ConfigDict(extra="forbid")

    target: Depth | None
    effective_target: Depth
    percent: int = Field(ge=0, le=100)
    nodes: list[NodeProgress]
    forks: list[ForkProgress]
    next: ContinueTarget | None


class ChoiceForm(BaseModel):
    """Body of the fork choice: the slug of the branch head."""

    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=1, max_length=64, pattern=SLUG_PATTERN)


class CurrentPath(BaseModel):
    """The path "My roadmap" opens; `slug` is null when no path is live."""

    model_config = ConfigDict(extra="forbid")

    slug: str | None
