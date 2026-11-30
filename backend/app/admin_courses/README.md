# admin_courses

Course approval and the live schedule for admins (roadmap item 20, spec feature 2
`course-approval`; design A04). Every route is admin-only (401 signed out, 403 otherwise).

## Endpoints
- `GET /api/admin/courses?status=all|in_review|published|draft&limit&offset`: `AdminCoursePage`
  plus `counts {in_review, published, draft}` (whatever the filter). Order: `in_review`, then
  `published` by `display_order`, then `draft`, then slug. Row: slug, title, status, trainer,
  `lesson_count`, first topic (`more` = other topics), `review_note`, `updated_at`; never a lesson
  URL. Three statements however many rows.
- `POST /api/admin/courses/{slug}/approve` (CSRF, `rate_limit("admin-write")`): `in_review` to
  `published`, clears the note. 404 `course_not_found` (unknown or malformed slug), 409
  `course_not_in_review`, 409 `course_incomplete` (no lessons).
- `POST /api/admin/courses/{slug}/request-changes` body `{note}` (1..500 characters after
  trimming, plain text): `in_review` to `draft` with the note; same errors, blank or long note 422.
- `GET /api/admin/live?when=all|upcoming|ended&limit&offset`: sessions, upcoming (not yet ended)
  soonest first then ended newest first. Row: slug, title, `starts_at`, `duration_minutes`,
  platform, trainer, `path_slug`, `registrations`, `state`
  (`today|upcoming|ended_recorded|ended_no_recording`; `today` is the app clock's Amman day).
  Never the join link or recording URL. Two statements.

## Table
Columns added to `courses`: `review_note` (null or 1..500 non-blank), `reviewed_at`,
`reviewed_by_account_id` (FK `account`, SET NULL). Approve and ask-for-changes stamp the last two.

## Rules
- Only `in_review` courses can be decided; the row is locked `FOR UPDATE` so two admins cannot both win.
- Approve clears the note; the public queries already show only `published` courses.
- Logs (`admin.course_approved`, `admin.course_changes_requested`) carry ids only.
- Seed (dev and test): `power-bi-step-by-step` (8 lessons) and `publishing-online-for-beginners`
  (5), `in_review`, with sample video URLs from the configured sample host.
