# tools

Operator tools that are not part of the API.

- `load_check.py`: 20 concurrent clients for 10 s over the public reads (`/api/health`,
  `/api/paths`, `/api/paths/web-development/map`, `/api/courses`, `/api/trainers`,
  `/api/live/sessions`) and, signed in as the demo student, `/api/me/dashboard` and
  `/api/me/roadmap`. Fails on any non-200 (5xx, 429), transport error, or p95 above
  `LOAD_P95_MS` (default 500). Run through `make load-check SLOT=n`, which recreates
  `tadrij_e2e_<n>`, seeds it, runs the API on 8200+n with the frozen clock and stops it after.
  Each client signs in, makes one unrecorded warm-up pass, and all start timing together, so
  start-up cost (first connections, password hashing) is not counted. Standard library only. The query-count guard lives in `tests/test_query_budget.py`.
