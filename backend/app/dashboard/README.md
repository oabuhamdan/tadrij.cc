# dashboard

The student's home (roadmap item 12, feature `dashboard`, design S02). Also holds the weekly goal (feature `weekly-goal`).

## Endpoint (signed-in account; always the session's; 401 `not_signed_in`)
- `GET /api/me/dashboard` -> `{focus, paths, next_session, deeper, weekly}`.
  - `focus` (null when no path is live): `path`, `target` (null when never saved), `effective_target`, `percent` (same as `GET /api/me/paths/{slug}/progress`), `next {slug, title, kind topic|fork, depth, hours}` (null when finished), `stops` (at most 5).
  - `Stop`: `slug, title, short_title, description, kind topic|fork|milestone, state done|current|next|later, percent` (percent only on the current topic: share of its levels up to the target that are done). `description` and `short_title` are additive to the planned contract (the strip shows a title and a description line).
  - `paths` (at most 10): live paths with a saved target, latest saved first: `slug, title, target, percent, started_topics, next_title`.
  - `next_session`: soonest registered session not ended (`my_live.service.next_registered_session`), else null.
  - `deeper`: `{path, topic, depth, summary}` or null.
  - `weekly`: `{goal_hours 2|4|6, saved, learned_minutes, ends_at}`; 6 and `saved` false until the student first chooses.
- `PUT /api/me/weekly-goal` body `{hours: 2|4|6}` (anything else, a missing field or an extra field is 422 `validation_error`; CSRF 403; 401) upserts the session account's goal and returns `weekly`.

## Tables
`weekly_goal` (`account_id` PK, FK cascade; `hours` CHECK in 2, 4, 6; `updated_at`), model in `models.py`.

## Rules
- `weekly.py`: the week runs Saturday 00:00 to next Saturday 00:00 in `MASAR_TZ` (`ends_at` is the end). `learned_minutes` = hours (x60) of `level_completion` rows completed in the week + durations of `lesson_completions` finished in it (one query each); derived, never tracked, scoped to the session's account.
- Focus path = `my_roadmap.current_path_slug` (latest saved target, else the first live path). Progress, `next` and `percent` come from `my_roadmap` (`load_many` loads every shown path in the same six queries).
- `stops.py`: route = nodes of the chosen branch in route order (unchosen branches left out). The current node (the `next` node) sits at index 2 when possible, clamped at both ends; before it `done` (the strip is positional: raising the target can make an earlier stop `current` again), directly after `next`, the rest `later`. With nothing left to do the last five are all `done` and none is `current`.
- `deeper.py`: topics tried from the most recently completed; the first whose level after its deepest completed one is written and deeper than the effective target is suggested.
- A fixed number of statements (about 15) whatever the path, topic and completion counts.
- Seed (`seed.py`, not in production): `nour@masar.example` also targets Essentials on `data-analysis`, saved before the web-development target so web stays "Continue".
