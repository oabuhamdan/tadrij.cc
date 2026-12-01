# fields

Admin-managed subject areas (a Field, ADR 0010) that group paths and trainers. Roadmap item 22
`any-field`, feature 1.

## Endpoints
- `GET /api/fields?limit=&offset=` (public, `limit` 1..100 default 50): `Page` of
  `{slug, name {ar,en}, path_count}` in `display_order, slug`; `path_count` counts live and
  coming-soon paths. One query however many fields.
- `GET /api/admin/fields` (admin): the same rows plus `display_order`, `trainer_count` and
  `draft_path_count`.
- `POST /api/admin/fields` (admin, CSRF, `rate_limit("admin-write")`) body `{name {ar,en}}`, each
  one line of 1..60 characters: 201 row, slug from the English name (`-2` on a clash, `field`
  without letters), last `display_order`.
- `PATCH /api/admin/fields/{slug}` (same guards) any of `name`, `display_order` (0..1000); at least
  one. Unknown or malformed slug: 404 `field_not_found`.
- `DELETE /api/admin/fields/{slug}` (same guards): 204; 409 `field_in_use` with `fields.paths` and/or
  `fields.trainers` (counts) while any path (draft too) or trainer uses it; 404 `field_not_found`.
- Admin paths and the public catalogue and trainers use fields too: see `admin_paths`, `roadmaps`,
  `trainers` READMEs.

## Tables
- `fields`: `slug` (unique, slug pattern), `name_ar`/`name_en` (1..60, not blank), `display_order`,
  timestamps. Index `(display_order, slug)`. `paths.field_id` and `trainers.field_id` are NOT NULL
  FKs with `ON DELETE RESTRICT`, indexed.
- Migration `202611301300_fields` creates the table with `software` and `data`, backfills paths
  (`data-analysis` and the sql, python or bi covers go to `data`, others `software`) and trainers
  (`specialty = data` goes to `data`), and drops `trainers.specialty` after copying it to `trainers_specialty_backup` (read only by
  `downgrade`, which restores each specialty exactly and drops the table; trainers created after
  the upgrade get `data` or `frontend`).

## Rules
- Other features import only `service.get_field_by_slug`, `service.field_ref` and `list_fields`.
- Creates take an advisory lock so slug and `display_order` stay unique; a delete locks the row so no
  path or trainer can be filed under it between the check and the delete.
- Seed (`seed.py`): `software`, `data`, `mechanical-engineering`, upserted on `slug`; runs before the
  `trainers` and `roadmaps` seeds.
- Logs `admin.field_created|updated|deleted` carry ids and field names only.

## Sample data

`seed.py` seeds the three fields. `sample_hvac.py` holds the non-tech sample (Decision "Any field"):
trainer `rami-zayed`, live path `hvac-basics` in `mechanical-engineering` (4 stops, one fork, one
milestone, levels for the first two stops). The `trainers`, `roadmaps` and `roadmap_map` seeds
build their own sample types from its tuples, so every seed stays idempotent.
