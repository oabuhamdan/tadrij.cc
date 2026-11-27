"""The review rules that are numbers: shared by the queue and the decisions."""

from datetime import timedelta

DECISION_STATUSES = ("accepted", "changes_requested", "duplicate", "declined")
"""The statuses an owner's decision leaves (the "done" tab); `snoozed` is a postponement."""

SNOOZE_DAYS = 7  # design note: O06 "a week, comes back to your inbox"
UNDO_WINDOW = timedelta(seconds=30)
REVIEW_TARGET_DAYS = 3  # design note: O06 "goal 3 days"
TRUSTED_MIN_ACCEPTED = 2
TRUSTED_MIN_RATIO = 0.75
