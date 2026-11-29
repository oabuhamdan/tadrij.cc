# review

The owner's queue of community contributions (O06, roadmap item 17). Features `review-queue`
(read) and `review-decide` (decisions, note, undo) are built.

## Endpoints (under `/api/owner`, `require_path_editor`: owner of the path or admin)
- `GET /owner/paths/{slug}/review?tab=waiting|snoozed|done&limit&offset`: `ReviewQueue` = page of
  items plus `counts {waiting, snoozed, done}` (independent of the tab), `decided_today`,
  `review_days` (null when none) and `target_review_days` (3). `limit` 1..50 (default 50), `offset`
  0..10000, `tab` outside the three values is 422. Signed out 401, student or other owner 403.

- `POST /owner/paths/{slug}/review/{id}/decision` body `{decision, note?}` with `decision` one of
  `accept`, `request_changes`, `duplicate`, `snooze`, `decline`; returns the updated `ReviewItem`.
- `POST /owner/paths/{slug}/review/{id}/undo`: returns the restored `ReviewItem`.
  Both: signed out 401, student or other owner 403, CSRF missing 403, an id that is unknown, hidden
  or of another path 404 `contribution_not_found`, `id` outside 1..2^31-1 or unknown decision 422.

## Tables
Reads `contributions`, `topics`, `topic_levels`, `account`, `paths`. Migration `review` adds
`contributions.snoozed_until`, check `snoozed_has_until` and index `(topic_id, status)`.

## Rules
- Waiting = `in_review` plus `snoozed` with `snoozed_until <= now` (a snooze ends by itself, no job),
  oldest first by `coalesce(resubmitted_at, submitted_at)`. Snoozed = `snoozed_until > now`, by that
  date. Done = accepted, changes_requested, duplicate, declined by `decided_at` desc. Hidden rows
  are in no tab and in no count.
- `decided_today` counts decision-status rows decided on `clock.today()` (platform zone).
- Author history (`track_record.py`): accepted and decided over all paths (hidden and undecided
  excluded); `trusted` at 2+ accepted and >= 75% accepted, else `new`.
- `possible_duplicate` (`duplicates.py`): another accepted, not hidden row of the same topic whose
  link (no scheme, `www.`, query, fragment or trailing slash; host lower case) or title (NFC,
  casefold, collapsed spaces) is equal. It also drives the check `not_in_topic`.
- Checks: `secure_link` (stored link is https), `not_in_topic`, `level_offered` (the topic has a
  `topic_levels` row for the depth). The server never fetches a user's link.
- `can_undo`: the caller made the row's last decision at most 30 s ago (`rules.UNDO_WINDOW`).
- Response items never carry the author's id or email, `hidden_at` or the reviewer's id.
- Fixed number of statements for any number of rows (path, counts, page, today, average, records,
  duplicates). `REVIEW_TARGET_DAYS = 3` is the design's goal value.
- Seed (`seed.py`): four more `in_review` rows on `web-development` (5 waiting); idempotent.
- Known limit: `possible_duplicates` loads the accepted, visible rows of the page's topics and compares
  normalized links and titles in Python (the normal form has no SQL equivalent); bounded by the
  accepted rows per topic, one query per page.

- Decisions (`decisions.py`, one `SELECT ... FOR UPDATE` on the row): only a waiting row can be
  decided (else 409 `not_waiting`: decided already, still snoozed). `accept`, `request_changes`,
  `duplicate`, `decline` set the status, `decided_at = now`, the reviewer and the note;
  `snooze` sets `snoozed_until = now + 7 days` (`SNOOZE_DAYS`) and the reviewer, stores no note.
  Every decision but snooze clears `snoozed_until`.
- `note` (`DecisionIn`): NFC, trimmed, 1..500 characters (`contributions.text.clean_text`), no
  control or bidi characters (422 `validation_error` on `note`); an empty or blank string is the
  same as none. `request_changes` and `decline` without one are 422 `note_required` on `note`.
- Undo: allowed for the reviewer who made the row's last decision, at most 30 s (`UNDO_WINDOW`)
  after it (for a snooze: after `snoozed_until - 7 days`), while the row still shows that
  decision; it restores `in_review` and clears note, `decided_at`, reviewer and `snoozed_until`.
  Otherwise 409 `not_undoable` (window passed, the author resent, someone else decided, or the
  author sent a declined link again).
- An accepted row is public through the community read (item 13); no `resources` row is made.
