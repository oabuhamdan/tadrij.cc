# owner_overview

What a path owner (or an admin) sees about the students of one path: the O01 overview (roadmap
item 14, feature `path-overview`). Read-only; no tables and no migration. The students list (O02)
arrives with feature `path-students`.

## Endpoints
- `GET /api/owner/paths/{slug}/overview?days=7|30|90` (`require_path_editor`, default 30; any other
  value is 422): `path`, `today`, `days`, `kpis`, `attention`, `health`, `at_risk`,
  `next_session`, `recent_ended_without_recording`. 401 signed out, 403 for a student or another
  owner (also for an unknown slug), 404 `path_not_found` only for an admin.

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
- Privacy (ADR 0009): only display names and `student_id`; never an email.

## Modules
`router.py` (HTTP), `overview_service.py` (assembles), `cohort.py` (loads), `rules.py` (pure),
`kpis.py`, `health.py`, `attention.py`, `schemas.py`, `seed.py` (demo progress of existing demo
accounts; no accounts added).
