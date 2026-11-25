"""Shapes of the target-depth endpoints; `Depth` is the shared name of a level of depth."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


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
