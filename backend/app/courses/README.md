# courses

Trainer-made courses (P04 catalogue; P05 and tracking come in later features of the item).

## Public endpoints (read only)
- `GET /api/courses?path=&limit=&offset=`: `Page[CourseCard]` of published courses by `display_order`, slug.
  `path` is an optional slug (1..64, slug pattern); a course matches when any topic it feeds belongs to
  that path; an unknown slug gives an empty page. `limit` 1..100, `offset` 0..10000.
- `GET /api/courses/paths`: live paths with at least one published course, with `course_count`.
- `GET /api/courses/{slug}`: `CourseDetail` = card fields plus `about`, `trainer.owns_path` (first live
  path the trainer owns, or null), `parts` (path, topic and levels in depth order, by path then step) and
  `lessons` (`position`, `title`, `duration_seconds`, `video_url`). Slug is validated (422 if malformed);
  an unknown or unpublished course is 404 `course_not_found`. `video_url` is null (and logged by course
  slug and position) unless it passes `embed_url_allowed`.
- `CourseCard`: `slug`, `title`, `summary`, `cover_url` (full URL or null), `lesson_count`, `duration_minutes`,
  `trainer` (same `Owner` shape as roadmaps), `path` (first linked path, or null). No ids or timestamps.

## Tracking endpoints (signed in, `require_student`; 401 `not_signed_in` signed out, CSRF on writes)
- `GET /api/courses/{slug}/tracking`: `CourseProgress` (`tracking`, `finished_positions`, `finished_count`,
  `lesson_count`, `next_position`, `completed_at`); not tracking is 200 with `tracking: false`.
- `PUT /api/courses/{slug}/tracking`: start tracking; idempotent, keeps the first `tracked_at`.
- `PUT|DELETE /api/courses/{slug}/lessons/{position}/finished`: mark or undo a lesson (idempotent).
  `position` 1..500 (422); 404 `lesson_not_found`; 409 `not_tracking` when the account does not track
  the course. Unknown or unpublished course is 404 `course_not_found` on every route.
- Rules (`tracking.py`): the account id comes only from the session; `completed_at` is stored when the
  last lesson is finished and cleared when any lesson is undone; the enrollment row is locked while
  a lesson changes so two requests cannot both miss completion.

## Tables
- `courses` (status `draft`, `in_review`, `published`; only `published` is public), `lessons`
  (unique `(course_id, position)`), `course_topics` (course feeds a topic at a level),
  `course_enrollments` and `lesson_completions` (tracking; used by later features and item 12).

## Rules
- `duration_minutes` is the sum of lesson seconds divided by 60, rounded; durations are the truth.
- Primary path: first by path `display_order`, then the topic's step; draft paths never show, but a `coming_soon` path can be a card's
  primary path although the filter pills (`/courses/paths`) list live paths only.
- Trainer `photo_url` only through `media_url`; an invalid stored value is null and logged by slug.
- Statement count is fixed per request (count, courses, trainers, sizes, primary paths).
- Course page statements are fixed (course, trainer, lessons, parts, owned path).
- Route order: `/courses/paths` is declared before any `/courses/{slug}` route.

## Seed
Six published courses (JavaScript 12 lessons = 284 min from the design, the others 150, 540, 420, 300,
360 min), linked to topics of web-development and data-analysis. Courses reference trainers of the trainers seed by slug and never create them. Every lesson's `video_url` is the sample
embed `https://www.youtube-nocookie.com/embed/M7lc1UVf-VE`. Data lives in `sample_courses.py`.
