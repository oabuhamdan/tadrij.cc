# live

Live training: scheduled live sessions of a path, student registrations and the calendar
(roadmap item 11). Writes of sessions and recordings belong to item 16, which must validate `recording_url` with
`validate_user_url` on write (reads only re-validate it).

## Endpoints
- `GET /api/live/sessions?when=upcoming|past&path=&trainer=&limit=&offset=`: `Page[LiveSessionCard]`.
  `upcoming` (default) = not yet ended, soonest first; `past` = ended with a recording, newest
  first. Unknown `path` or `trainer` slug gives an empty page; a malformed one or a bad `when` is 422.
- `GET /api/live/calendar?from=&to=`: `{items: [LiveSessionCard]}` of sessions with
  `from <= starts_at < to`, ordered `starts_at, slug`, capped at 300 (the window is bounded, so no
  pagination). Both bounds required, timezone-aware ISO 8601; `to > from` and at most 62 days,
  else 422 `validation_error`. Served by the `starts_at` index; no ids or private URLs.
- `GET /api/live/paths`: live paths with at least one session (filter chips), catalogue order.
- `GET /api/live/sessions/{slug}/calendar.ics?lang=ar|en`: one-event calendar file; unknown or
  malformed slug is 404 `session_not_found`.
- `GET /api/live/sessions/{slug}`: `LiveSessionDetail` (public; the viewer is optional, a bad or
  expired cookie is a visitor). Description, prepare list, linked path/topic/level, trainer with
  role and `owner_of`, `recording_url` and `recording_embed_url` (only once ended), `viewer` (null
  for a visitor, else `{registered, join_url, can_join}`). Unknown or malformed slug: 404.
- `PUT /api/live/sessions/{slug}/registration`: signed-in student, CSRF; 201 first time, 200
  after (one row); 409 `session_ended`. `DELETE` same path: idempotent 204; 409 once ended.

## Tables
- `live_sessions`: bilingual title and optional description, `starts_at`, `duration_minutes`
  (5..480), `platform` (zoom|teams), private `join_url` and optional `recording_url` (https only),
  trainer, path, optional topic and level (a level needs a topic). `ends_at` is derived.
- `live_session_prep_items`: "before the session" texts, unique on `(session_id, position 1..10)`.
- `live_registrations`: one per `(session, account)`, read by feature 2 and item 12.

## Rules
- `states.session_status`: upcoming until 10 minutes before the start, `starting_soon` until the
  start, `live` until the end, then `ended`; a session is upcoming until it ends (ADR 0004).
- Times come only from the app clock (`core/clock`).
- The card never carries ids, the join link or the recording URL.
- The `.ics` is built from stored values only: text escaped, control characters dropped, lines
  folded at 75 octets on character boundaries, CRLF line ends, no join link.
- `states.can_join`: the join link (`join_url`, `can_join`) exists only for the registered viewer
  from 10 minutes before the start until the end; the stored URL is re-validated as https on read.
- `recordings.embed_url`: YouTube (watch, youtu.be, embed) and Vimeo (numeric id) links become the
  privacy-domain embed, only when that host is in `MEDIA_ALLOWED_HOSTS`; otherwise null. Video ids
  are 3 to 32 of `[A-Za-z0-9_-]` because the seed uses readable sample ids.
- Seed (`seed.py`): the design's seven sessions upserted on `slug`, prep items on position.
- Public endpoints and registration only see sessions of `live` and `coming_soon` paths; a draft path's sessions are 404 (SEC-01, `docs/security-review.md`). Cancelling your own registration (`DELETE .../registration`) is allowed whatever the path's status.
