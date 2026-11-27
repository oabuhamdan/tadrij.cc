# my_courses

The student's course list (roadmap item 12, feature `my-courses`, design S04): tracked published courses with progress, in two tabs.

## Endpoint (signed-in account; always the session's)
- `GET /api/me/courses?status=in_progress|completed&limit=&offset=` -> `{items, total, limit, offset, counts {in_progress, completed}}`. `status` defaults to `in_progress`; anything else is 422 `validation_error`. `limit` 1..100, `offset` 0..10000. 401 `not_signed_in`.
- Item: `slug`, `title`, `cover_kind`, `trainer {slug, name}`, `lesson_count`, `finished_count`, `percent`, `next_lesson {position, title, minutes} | null`, `tracked_at`, `completed_at`. No ids.

## Tables
None of its own: reads `course_enrollments`, `lesson_completions`, `lessons`, `courses`, `trainers`.

## Rules (`service.py`)
- Only published courses; `completed_at` (kept by the course tracking API) decides the tab.
- Percent is the floor of 100 * finished / lessons, 100 once completed. `next_lesson` is the first unfinished lesson (minutes rounded, at least 1).
- In progress: latest of last finished lesson and `tracked_at`, newest first, then slug. Completed: `completed_at` newest first, then slug.
- Three queries however many courses (counts, page, next lessons).
- Seed (`seed.py`, not in production): `nour@masar.example` tracks git-and-github (3 finished), sql-for-data-analysis (2), and finished javascript-from-scratch.
