"""What a path needs to go live: the one definition (ADR 0018), plus advice that never blocks."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.roadmaps.models import Path

Missing = Literal["owner", "audience", "hours"]
Advice = Literal["no_topics", "owner_hidden", "not_reviewed"]


class GoLive(BaseModel):
    """Whether a path may be live, what blocks it, and what is only worth doing."""

    model_config = ConfigDict(extra="forbid")

    ready: bool
    missing: list[Missing]
    advice: list[Advice]


def missing(path: Path) -> list[Missing]:
    """The items a live path lacks: an owner, an audience and hours (a draft may lack them)."""
    gaps: list[Missing] = []
    if path.owner_id is None:
        gaps.append("owner")
    if path.audience is None:
        gaps.append("audience")
    if path.hours_essentials is None:
        gaps.append("hours")
    return gaps


def go_live(
    path: Path, topic_count: int, owner_listed: bool | None, last_reviewed_on: date | None
) -> GoLive:
    """The go-live state of `path`; `owner_listed` is None when it has no owner."""
    gaps = missing(path)
    advice: list[Advice] = []
    if topic_count == 0:
        advice.append("no_topics")
    if owner_listed is False:
        advice.append("owner_hidden")
    if last_reviewed_on is None:
        advice.append("not_reviewed")
    return GoLive(ready=not gaps, missing=gaps, advice=advice)
