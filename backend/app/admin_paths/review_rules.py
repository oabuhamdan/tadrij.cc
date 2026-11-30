"""When a live path's review is late (design A03: reviewed at least every 90 days)."""

from datetime import date

REVIEW_EVERY_DAYS = 90


def overdue_days(status: str, last_reviewed_on: date | None, today: date) -> int | None:
    """Days past the 90-day window, or None when the path is not late or has no review date.

    Only a live path can be late. A live path never reviewed is late with no day count, which
    the row shows as `review_overdue` with `review_overdue_days` null (see `is_overdue`).
    """
    if status != "live" or last_reviewed_on is None:
        return None
    late = (today - last_reviewed_on).days - REVIEW_EVERY_DAYS
    return late if late > 0 else None


def is_overdue(status: str, last_reviewed_on: date | None, today: date) -> bool:
    """True for a live path reviewed more than 90 days ago or never."""
    if status != "live":
        return False
    return last_reviewed_on is None or overdue_days(status, last_reviewed_on, today) is not None
