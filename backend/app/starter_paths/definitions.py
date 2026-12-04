"""The shape of a starter path and the two helpers that keep its resource lists short."""

from dataclasses import dataclass
from datetime import date

from app.roadmap_map.level_samples import LevelSample, Pair, ResourceSample


@dataclass(frozen=True)
class StarterTopic:
    """One stop of a linear path: it comes after the previous topic of the path."""

    slug: str
    title: Pair
    short_title: Pair
    description: Pair
    x: int  # map position, measured from the reading start edge (roadmap_map README)
    y: int
    levels: tuple[LevelSample, ...]  # depth 1 first, at most three


@dataclass(frozen=True)
class StarterPath:
    """A live path owned by the editorial team, its topics in route order."""

    slug: str
    title: Pair
    summary: Pair
    field_slug: str
    audience: str
    hours: tuple[int, int, int]  # essentials, practitioner, mastery
    display_order: int
    reviewed_on: date
    topics: tuple[StarterTopic, ...]


def video(video_id: str, title: Pair, channel: str) -> ResourceSample:
    """A YouTube video (the watch page, not an embed)."""
    return ResourceSample(
        "video",
        title,
        f"https://www.youtube.com/watch?v={video_id}",
        meta=(f"{channel} · يوتيوب", f"{channel} · YouTube"),
    )


def article(url: str, title: Pair, source: str) -> ResourceSample:
    """An article or documentation page on the web."""
    return ResourceSample("article", title, url, meta=(f"{source} · مقال", f"{source} · article"))
