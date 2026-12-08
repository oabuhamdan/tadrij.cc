# admin_paths

Paths and owners for admins (roadmap item 20, spec feature 4 `path-owners`; design A03).
Every route is admin-only (401 signed out, 403 otherwise).

## Endpoints
- `GET /api/admin/paths?limit&offset`: paths in `display_order, slug`. Row: slug, title, status, `field {slug, name}`,
  `owner` and `backup_owner` (`{slug, name, has_account}`), audience, `hours`, `last_reviewed_on`,
  `review_overdue`, `review_overdue_days`, `students`, `topics`, `go_live {ready, missing, advice}`. Four statements however many rows.
- `GET /api/admin/paths/owner-options?limit&offset`: every trainer profile with `has_account`.
- `POST /api/admin/paths` (CSRF, `rate_limit("admin-write")`) body `{title {ar,en} 1..120,
  summary {ar,en} 1..400, field (slug, required), cover_url (optional)}`: a `draft` with a slug from the English title (`-2` on a
  clash, `path` without letters), last `display_order`, empty review. 201 row.
- `PATCH /api/admin/paths/{slug}` (same guards) any of `field` (slug), `cover_url` (null clears), `owner`, `backup_owner` (slug or null),
  `status`, `audience`, `hours`, `reviewed_on`, `title`, `summary` (`{ar,en}` as on create, never null; the slug never changes); at least one. Errors: 404 `path_not_found`
  (unknown or malformed slug), 404 `trainer_not_found`, 422 `validation_error` with `fields.field = invalid_choice` (unknown field slug on create or patch),
  422 `fields.cover_url = invalid_url` (not a media key or https URL on the media host or `MEDIA_ALLOWED_HOSTS`; max 2048; no whitespace),
  422 `backup_same_as_owner`,
  `backup_without_owner`, `invalid_hours` (1 <= essentials <= practitioner <= mastery <= 2000),
  `invalid_review_date` (after today or before 2020-01-01), 409 `path_incomplete` (`fields` names
  `owner`, `audience`, `hours`) when the result is live and lacks them.

## Tables
`paths.backup_owner_id` (FK `trainers`, SET NULL, indexed, check `ck_paths_backup_distinct`:
a backup needs an owner and differs from it). A review writes `path_profile.last_reviewed_on`.

## Rules
- Go-live (`go_live.py`, ADR 0018): `missing` is the one definition of the live rule (owner, audience,
  hours) and drives the 409 `path_incomplete`. `ready` is `missing == []`. `advice` never blocks:
  `no_topics` (no `kind=topic` node), `owner_hidden` (owner profile `listed = false`),
  `not_reviewed` (no review date). Computed per row from the owner join and the topic counts.
- Owner access stays `roadmaps.ownership` (trainer profile to account); changing `owner_id` moves
  the owner panel with it. The backup is informational: it grants no rights.
- Overdue (`review_rules`): only a live path; more than 90 days since the review, or never
  reviewed (`review_overdue_days` null). `students` and `topics` follow the owner screens.
- Creates take an advisory lock so slug and `display_order` stay unique.
- Logs `admin.path_created` and `admin.path_updated` carry ids and field names only.
- Seed: backup owners `omar-khatib` (web-development) and `reem-zoubi` (data-analysis), set only
  while the path has none.
