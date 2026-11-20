# Landing page

Public stats endpoint for the home page hero.

## Endpoints

- `GET /api/landing/stats`: Platform stats (open paths, stops, trainers) — public, no auth

## Rules

- **live_paths**: count of paths with `status = 'live'`; draft and coming-soon contribute 0
- **stops**: count of topics of kind `'topic'` on live paths (excludes fork, milestone)
- **trainers**: count of distinct `owner_id` on live paths

No ids, names, or emails in the response. The endpoint is read-only and sent `Cache-Control: no-store`.

## Tables

Reads from:
- `paths` (status filter)
- `topics` (kind filter, path_id join)

No new tables.
