# path_editor

The owner API behind the path editor (O03, roadmap item 15). Edits are saved live and students see
them at once; "publish" only stamps the review (ADR 0008). Feature `editor-shell` is built; links,
topics, levels and resources arrive with the next features.

## Endpoints (all under `/api/owner`)
- `GET /owner/paths` (`require_owner`): `Page[{slug, title, status}]` of the paths the account owns,
  `display_order, slug`; `limit` 1..50 (default 50), `offset` 0..10000.
- `GET /owner/paths/{slug}/editor` (`require_path_editor`): header numbers, stats, links and nodes
  (route order, parents, levels available, map coordinates). Fixed number of queries.
- `POST /owner/paths/{slug}/publish` (`require_path_editor`): sets `path_profile.published_at` and
  `last_reviewed_on` (today, app clock); 409 `path_not_live` unless the path is `live`; idempotent.

## Tables
Reads `paths`, `topics`, `topic_profile`, `topic_links`, `topic_levels`, `resources`, `resource_steps`,
`resource_links`, `path_links`, `trainers.user_id`. Adds `path_profile.published_at` and makes
`topics (path_id, step, step_position)` unique `DEFERRABLE INITIALLY IMMEDIATE` (migration
`path_editor`) so one transaction can renumber steps.

## Rules
- Access (`policy.py`): `require_owner` = signed in and owns a path (401, 403). `require_path_editor`
  = owns that path (`roadmaps.ownership`) or is an admin; anyone else is 403 whether or not the slug
  exists, an admin gets 404 `path_not_found` for an unknown or malformed slug. It returns the path id;
  services never take an id from the URL or body.
- Readiness (`readiness.py`, the one definition): a resource is complete with at least 4 of 5
  details (about, a step, done-when, a link = main url or extra link, notes); a bilingual field
  counts only when both languages are filled. `readiness_percent` = round half up of complete /
  resources, 0 with no resources. Counts cover `kind = topic` nodes only; unavailable levels = 3 x
  topics - levels written.
- `has_unpublished_changes` = `published_at` is null or `paths.updated_at` is later. Every write calls
  `touch.touch_path` (puts `updated_at` after `published_at` even on a frozen clock); publish never
  stamps before the last edit and does not bump `updated_at`.
- `last_published_on` is `path_profile.last_reviewed_on`, the date the visitor map shows.
- Panels: `auth.service.panels_for` gives `owner` to an account that owns a path.

## Modules
`router.py` (HTTP), `policy.py` (access), `overview_service.py` (overview, publish),
`picker_service.py`, `readiness.py`, `touch.py`, `schemas.py`; shared `roadmaps/ownership.py`.
