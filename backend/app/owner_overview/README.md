# owner_overview

What a path owner (or an admin) sees about the students of one path: the O01 overview (roadmap
item 14, feature `path-overview`). Read-only; no tables and no migration. The students list and
panel (O02, feature `path-students`) are in the same folder.

## Endpoints
- `GET /api/owner/paths/{slug}/overview?days=7|30|90` (`require_path_editor`, default 30; any other
  value is 422): `path`, `today`, `days`, `kpis`, `attention`, `health`, `at_risk`,
  `next_session`, `recent_ended_without_recording`. 401 signed out, 403 for a student or another
  owner (also for an unknown slug), 404 `path_not_found` only for an admin.
- `GET /api/owner/paths/{slug}/students?group=risk|active|new|all&q=&limit=&offset=` (same policy):
  a page of `OwnerStudentRow` plus `counts {risk, active, new, all}` (they ignore `group` and `q`).
  `q` is stripped, at most 80 characters, a literal case-insensitive substring of the name (blank
  is no search). Oldest last activity first, never-active last, then id. 422 for a bad group,
  `limit` outside 1..100, `offset` outside 0..10000.
- `GET /api/owner/paths/{slug}/students/{student_id}` (id 1..2^63-1, else 422): the row plus
  `stops`, `weeks`, `active_weeks`, `hint`. 404 `student_not_found` for any id that is not a
  student of this path (another path's student, a non-student, unknown: one body).

## Reads
`account`, `path_target`, `level_completion`, `fork_choice`, `topics`, `topic_links`,
`topic_levels`, `path_profile`, `live_sessions`, `live_registrations`. The existing indexes cover
the filters (`level_completion.topic_id`, `path_target.path_id`); none added. A fixed number of
queries whatever the number of students or topics.

## Rules (CONTEXT.md "Student of a path", "Stalled student", "Path health")
- Cohort (`cohort.py`): accounts with a target on the path or a completion on its topics.
- Days are Amman calendar days; the window is the last `days` days ending today, the previous
  window the `days` before. 90 days are drawn in 3-day buckets (30 points).
- KPIs (`kpis.py`): `students` (change = accounts created in the window), `active` (completion in
  the last 7 days, change = share of the cohort; the period switch does not move it, design
  "active this week"), `first_topic` (Essentials of the first topic stop; change in points), `levels_finished`
  (change in percent against the previous window, null when that was 0).
- Health (`health.py`, `rules.py`): one entry per `topic` stop in route order; `no_data` under 3
  students who started it, else the Essentials share bands 70 good, 50 watch, below bad. A level
  needs an update when at least 3 students reached it and under 50% continue.
- Stalled: at least one completion, last one 10 or more days ago, progress under 100%.
- Attention (`attention.py`): a list of source functions; item 17 adds contributions.
- Students (`student_rules.py`, `students_service.py`): flag is the first of risk, new (account
  created in the last 30 days), active (a level in the last 7 days), else steady; the groups are
  those conditions and overlap (a student can be both risk and new). `stops` are the counted
  topics (unchosen branches left out): done = Essentials finished, current = topic of the latest
  completion when not done, else the first not done after it. `weeks` are 8 rolling 7-day
  buckets ending today. Hint: `not_started` (no level), `finished` (100%), `stalled`, `steady`
  (active) or `quiet` (neither).
- Scale: the cohort is loaded whole per request and filtered, sorted and paged in memory (fine at
  current scale; SQL aggregation is deferred past about 5,000 students, see the spec).
- Privacy (ADR 0009): only display names and `student_id`; never an email.

## Modules
`router.py` (HTTP), `overview_service.py` (assembles), `cohort.py` (loads), `rules.py` (pure),
`kpis.py`, `health.py`, `attention.py`, `student_rules.py`, `students_service.py`,
`students_schemas.py`, `schemas.py`, `seed.py` (demo progress of existing demo
accounts; no accounts added).
