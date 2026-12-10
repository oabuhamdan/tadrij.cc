# roadmap_map

The visitor's map of one live path (P03, M02): header facts, the owner's links and every node.

## Endpoint
- `GET /api/paths/{slug}/map` (public): `PathMap` with `slug`, `title`, `summary`, `audience`, `hours`, `owner`,
  `last_reviewed_on`, `links [{kind, label, url}]`, `topic_count` (kind `topic` only) and
  `nodes [{slug, kind, title, short_title, description, step, step_position, map_x, map_y, available_levels, comes_after}]`.
- `GET /api/paths/{slug}/topics/{topic_slug}` (public): `TopicDetail` with `slug`, `kind`, `title`, `description`,
  `comes_after`/`leads_to [{slug, title}]` (map order) and `levels [{depth, summary, hours, outcomes, checklist,
  resources [{kind, title, meta, url, about, steps, links [{label, url}], done_when, tip}]}]` (empty for fork and
  milestone). 404 `path_not_found` as below, 404 `topic_not_found` for an unknown or malformed topic slug.
- 404 `path_not_found` (one body) for a malformed slug (not 1..64 chars of the slug pattern), an unknown path, a draft and a coming-soon path.

## Tables
- `path_profile` (one per path): `last_reviewed_on`.
- `path_links`: owner's community links, `position` 1..10, `kind` in discord, telegram, whatsapp, github, youtube, link; unique `(path_id, position)`.
- `topic_profile` (one per node): `map_x`, `map_y` 0..2000, bilingual description.
- `topic_links`: `topic_id` comes after `after_topic_id`; no self link; index on `after_topic_id`.
- `topic_levels` (unique `(topic, depth)`, depth 1..3, hours 1..500), `level_outcomes`, `level_checklist_items`
  (PK `(level, position)`), `resources` (kind video/article/book/project, url required unless project, unique
  `(level, position)`), `resource_steps`, `resource_links`; all cascade from the topic.

## Rules
- Fork and milestone are `topics` rows (`kind` fork or milestone) at `step_position` 20 on the step they close, so the catalogue still counts only `kind = topic`.
- Map position is measured from the reading start edge (`map_x = 900 - x` of the Arabic prototype), so one layout mirrors; a node with no profile has null coordinates and the frontend lays it out.
- `owner` is null when the owner's trainer profile is unlisted (ADR 0018); the rest of the map is unchanged.
- A link whose stored url is not valid https is dropped and logged by path slug; owner photo only through `media_url`.
- Nodes are ordered by step then position; `comes_after` follows the same order. A fixed number of queries for any number of topics.
- `available_levels` is the real count of `topic_levels` (0 for fork and milestone).
- Each resource has a `language` (`ar` or `en`, check constraint, default `ar`; a `project` is always `ar`). `ResourceOut.language` lets the visitor's resource card show the "English only" badge; the public list of `en` rows is feature `missing_arabic`. Migration `resource-language` marked every existing non-project resource with a url `en` (the content team re-labels them); the seed marks three sample resources `en`. Partial index `ix_resources_english (level_id) WHERE language = 'en'`.
- A stored resource url that fails `validate_user_url` is returned null and a link with one is dropped, logged by topic slug only. A topic's detail takes a fixed number of statements (one per table) for any number of levels and resources.
- Seed levels (`level_seed.py`, data in `level_samples.py`): web 3,3,1,2,3,1,2,2,1 and data 3,3,2,2,2; `javascript` and `git` carry the design's detailed data, other topics its generated placeholders; no live-session resources (item 11).
- Seed: web-development (11 nodes, 3 links) and data-analysis (7 nodes, 1 link); mobile-development has no map.

## Depth maps (feature depth-maps)
- `GET /api/paths/{slug}/map?depth=essentials|practitioner|mastery` (optional, anything else is 422): only topics with `from_depth <= depth`, `comes_after` with hidden topics bypassed (`depth_trail.py`, derived never stored), `map_x/map_y` of that depth's override else the base, `topic_count` of the shown topics. Without `depth` every node comes back with the stored trail and base position.
- Every node also carries `from_depth` (1..3, default 1) and `positions [{depth 1..3, map_x, map_y}]` so the client can switch depth without a request.
- Tables: `topics.from_depth` (check 1..3; forks and milestones stay 1) and `topic_depth_positions` (PK `(topic_id, depth)`, depth 1..3, coordinates 0..2000, cascade from the topic).
- A path whose topics all have `from_depth = 1` and no override answers exactly as before.
