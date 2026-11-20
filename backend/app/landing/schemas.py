"""Response shapes for the landing page: stats only, no ids or names."""

from pydantic import BaseModel, ConfigDict


class LandingStats(BaseModel):
    """Platform counts: open paths, stops on them, and their trainers (all distinct).

    No ids, names or emails. These are public display numbers read once at page load.
    """

    model_config = ConfigDict(extra="forbid")

    live_paths: int
    stops: int
    trainers: int
