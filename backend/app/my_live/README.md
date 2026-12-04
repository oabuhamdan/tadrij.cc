# my_live

The student's live sessions (roadmap item 12, feature `my-live`, design S05): registered sessions, recordings missed and the side-menu badge.

## Endpoints (signed-in account; always the session's; 401 `not_signed_in`)
- `GET /api/me/live/registrations?limit=&offset=` -> `{items, total, limit, offset}`: registered sessions not ended, `starts_at, slug` order.
- `GET /api/me/live/recordings?limit=&offset=`: registered sessions that ended and have a recording, newest first; `join_url` always null.
- `GET /api/me/badges` -> `{live}`: registered sessions not ended starting within 24 h.
- Item: `slug, title, starts_at, ends_at, duration_minutes, platform, status, join_opens_at, join_url, has_recording, trainer {slug, name}, path {slug, title}`. No ids, no recording URL.

## Tables
None of its own: reads `live_registrations`, `live_sessions`, `trainers`, `paths`.

## Rules (`service.py`)
- `status` is `live.states.session_status`; `join_url` is returned only while `can_join` (10 minutes before the start until the end), otherwise null; `join_opens_at` is `starts_at - 10 min`.
- "Missed" means registered, ended, recording available (no attendance is recorded).
- `next_registered_session(session, account_id)` gives the dashboard the soonest not-ended session.
- Two statements per list however many sessions (count, page).
- Seed (`seed.py`, not in production): `nour@tadrij.example` is registered for first-github-repo, js-qa and excel-pivot-tables.
