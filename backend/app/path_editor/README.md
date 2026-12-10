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

## Path links (feature `path-links`)
- `PUT /owner/paths/{slug}/links` (`require_path_editor`): body `{links: [{kind, label: {ar, en}, url}]}`,
  0..10 rows, list order = position 1..n; replaces all rows in one transaction (delete, then insert)
  and returns `{links}` in order. The visitor `GET /paths/{slug}/map` reads the same rows.
- Limits: label 1..80 characters per language after trimming, `kind` one of discord, telegram,
  whatsapp, github, youtube, link; bodies are `extra="forbid"`. Shape errors are `validation_error`
  with `fields["links.2.label.en"]`.
- Url rules (`links_service`): `validate_user_url` (https, no user-info, no IP host, at most 2048)
  else 422 `invalid_url`; then `HOSTS_BY_KIND` (kind `link` accepts any host) else 422
  `link_host_mismatch`. Both name the row in `fields` (`links.2.url`). Stored urls are normalized.
- Every write calls `touch_path`. Modules: `links_service.py`, `links_schemas.py`.

## Topic map (feature `topic-map`)
- `POST /owner/paths/{slug}/topics` (`require_path_editor`): `{kind: topic|fork|milestone, title: {ar, en},
  comes_after: slug | null}` -> 201 `EditorNode`. Titles 1..120 characters per language after trimming
  (NFC, one line, no control characters). The slug comes from the English title, is unique within the
  path and never changes (`topics_service.slugify`).
- `PATCH /owner/paths/{slug}/topics/{topic_slug}`: `{title?, comes_after?}` (at least one; `comes_after: null`
  makes a topic the first one) -> `{topics: [EditorNode]}` of the whole path. A move replaces all of the
  node's parents (also a seeded multi-parent node) and renumbers steps and slots of the path in one
  transaction (`layout.assign_slots`; the unique `(path, step, step_position)` constraint is deferred
  while rows move and checked again at the end).
- `DELETE /owner/paths/{slug}/topics/{topic_slug}`: 204; levels, resources, profile and links cascade; live
  sessions about it stay on the path with no topic and no level.
- Layout rules (`layout.py`): step = highest parent step + 1 (1 without parent); a fork or milestone sits on
  its parent's step in slot 20; a topic takes the lowest free slot 1..19 (else `step_full`); a node that
  stays on its step keeps its slot on a renumber. New coordinates: parent x + 200, first y at or after the
  parent's y that is 100 from every node in that column (max 2000); none when the parent has none.
  Existing nodes never move.
- Errors (422 unless noted): `would_cycle`, `parent_must_be_topic`, `needs_parent` (a fork or milestone, or
  a second first topic), `too_many_topics` (60 nodes), `step_full`; 404 `topic_not_found` (a slug of another
  path is not found); 409 `topic_has_followers`, 409 `topic_has_progress` (a learner completed a level of it
  or chose it at a fork, item 7 tables: see the spec's Deviations), 409 `topic_has_contributions` (an
  in-review, accepted, changes-requested or snoozed contribution; declined and duplicate ones cascade).
  A delete also drops the topic from any course that lists it (`course_topics` cascade, by design: the
  course keeps its other topics).
- Every write locks the path row, runs in one transaction and calls `touch_path`.
- Modules: `topics_service.py`, `topics_schemas.py`, `layout.py` (pure).

## Level editor (feature `level-editor`)
- `GET /owner/paths/{slug}/topics/{topic_slug}/editor` (`require_path_editor`): `{slug, kind, title, comes_after,
  levels}`; always three `LevelEdit` (depth 1..3, `offered`, `state` unavailable|complete|needs_details,
  summary, hours, checklist, resources with `complete` and `detail_count`), none for a fork or milestone.
  A fixed number of statements whatever the number of resources.
- `PUT .../levels/{depth}` (depth 1..3, else 422): `{summary 1..300, hours 1..500, checklist 0..10 x 1..200}`
  offers or updates the level and replaces the checklist; outcomes and resources stay. 409 `level_order`
  when depth d-1 is not offered; 422 `no_levels` for a fork or milestone.
- `DELETE .../levels/{depth}`: 204, cascades checklist, outcomes, resources. 409 `level_order` while a deeper
  level exists, 409 `level_has_progress` while a learner completed it (`level_completion`, same guard as a
  topic delete; see the spec's Deviations), 409 `level_has_contributions` while an in-review, accepted,
  changes-requested or snoozed contribution targets that topic and depth, 404 `level_not_found`. Live
  sessions on that level keep their topic and lose the level.
- `POST .../levels/{depth}/resources` (201), `PUT .../resources/{id}`, `DELETE .../resources/{id}` (204).
  Body: kind video|article|book|project, title 1..160, optional meta 1..160, url, optional about 1..500, steps
  0..10 x 1..200, links 0..5 (label 1..80, url), optional done_when and tip 1..300 (per language).
- Rules: `url` required unless `project` (422 `validation_error`, `fields.url = missing`); a project with a
  url is 422 `url_not_allowed`; every url passes `validate_user_url` (https, normalised, 2048) else 422
  `invalid_url` naming the field (`links.1.url`); an optional text is filled in both languages or neither (422
  `both_languages`); 409 `level_not_offered`, 409 `too_many_resources` (20); 404 `resource_not_found` for an id
  not on that topic and level of that path. New resources take position max+1; a delete moves later ones up;
  untouched resources keep their ids. Every write locks the path, is one transaction and calls `touch_path`.
- Level `state`: not offered = unavailable; offered with every resource complete (4 of 5 details, see
  Readiness) and at least one resource = complete; else needs_details (design `levelState`).
- Modules: `levels_service.py` (read, put, delete), `resources_service.py`, `levels_schemas.py`, `lookup.py`
  (lock path, find topic, shared with `topics_service`). Resource urls are links, never embeds, so no media allowlist applies.

## Depth maps (feature depth-maps)
- `PATCH /api/owner/paths/{slug}/topics/{topic_slug}` also takes `from_depth` 1..3 (422 `from_depth_topics_only` for a fork or milestone above 1).
- `PUT|DELETE /api/owner/paths/{slug}/topics/{topic_slug}/positions/{depth}` (depth 1..3): set `{map_x, map_y}` (0..2000) or reset to the base position (idempotent). Both return the `EditorNode`.
- `EditorNode` gains `from_depth` and `positions [{depth, map_x, map_y}]`.

## Resource language (feature `missing-arabic`)
- `ResourceBody.language` (`ar` | `en`, optional, default `ar`) and `ResourceEdit.language` carry the language of the linked material. Because `PUT .../resources/{id}` replaces every field, an omitted `language` resets the resource to `ar` (send `en` again to keep it); a `project` is stored as `ar` whatever is sent. The AI tools take the same body, so `create_resource` and `replace_resource` accept it too (see `ai_paths`).
