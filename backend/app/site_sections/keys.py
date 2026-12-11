"""The public section keys and their fixed rules (ADR 0015, CONTEXT.md 'Public section')."""

from enum import StrEnum


class SectionKey(StrEnum):
    """The public sections (CONTEXT.md "Public section")."""

    roadmaps = "roadmaps"
    courses = "courses"
    live = "live"
    calendar = "calendar"
    trainers = "trainers"
    contact = "contact"
    community = "community"
    missing_arabic = "missing-arabic"


MENU_KEYS = (
    SectionKey.roadmaps,
    SectionKey.courses,
    SectionKey.live,
    SectionKey.calendar,
    SectionKey.trainers,
    SectionKey.contact,
    SectionKey.missing_arabic,
)
LOCKED = frozenset({SectionKey.roadmaps})  # ADR 0015: never hidden
REQUIRES = {SectionKey.calendar: SectionKey.live}  # hidden while the required section is
DEFAULT_POSITIONS = {key: number for number, key in enumerate(SectionKey, start=1)}
