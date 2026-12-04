"""The `.ics` file of one session, built only from validated stored values (RFC 5545)."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime

from app.live.schemas import Language

PLATFORM_NAMES = {"zoom": "Zoom", "teams": "Teams"}
MAX_LINE_OCTETS = 75
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


@dataclass(frozen=True)
class CalendarEvent:
    """What the file says about a session; the join link is private and never included."""

    slug: str
    title: str
    trainer_name: str
    platform: str
    starts_at: datetime
    ends_at: datetime


def escape_text(value: str) -> str:
    """Escape a TEXT value: backslash, semicolon, comma and newlines; drop other controls."""
    cleaned = _CONTROL.sub("", value.replace("\r\n", "\n").replace("\r", "\n"))
    return (
        cleaned.replace("\\", "\\\\").replace(";", r"\;").replace(",", "\\,").replace("\n", "\\n")
    )


def fold(line: str) -> str:
    """Fold a content line at 75 octets, never inside a UTF-8 character; CRLF + space joins."""
    parts: list[str] = []
    current = ""
    budget = MAX_LINE_OCTETS
    for char in line:
        size = len(char.encode())
        if len(current.encode()) + size > budget:
            parts.append(current)
            current, budget = "", MAX_LINE_OCTETS - 1
        current += char
    parts.append(current)
    return "\r\n ".join(parts)


def _stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def build_ics(event: CalendarEvent, now: datetime) -> str:
    """The calendar file of `event`, CRLF-terminated lines; `now` is the app clock (DTSTAMP)."""
    description = f"{event.trainer_name} on {PLATFORM_NAMES[event.platform]}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Tadrij//Live training//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{event.slug}@tadrij",
        f"DTSTAMP:{_stamp(now)}",
        f"DTSTART:{_stamp(event.starts_at)}",
        f"DTEND:{_stamp(event.ends_at)}",
        f"SUMMARY:{escape_text(event.title)}",
        f"DESCRIPTION:{escape_text(description)}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "".join(f"{fold(line)}\r\n" for line in lines)


def title_for(title_ar: str, title_en: str, lang: Language) -> str:
    """The title in the requested language."""
    return title_ar if lang == "ar" else title_en
