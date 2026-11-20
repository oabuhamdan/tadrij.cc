# roadmap_map

The visitor's map of one live path (P03, M02): header facts, the owner's links and every node.

## Endpoint
- `GET /api/paths/{slug}/map` (public): `PathMap` with `slug`, `title`, `summary`, `audience`, `hours`, `owner`,
  `last_reviewed_on`, `links [{kind, label, url}]`, `topic_count` (kind `topic` only) and
  `nodes [{slug, kind, title, short_title, description, step, step_position, map_x, map_y, available_levels, comes_after}]`.
- 404 `path_not_found` (one body) for a malformed slug (not 1..64 chars of the slug pattern), an unknown path, a draft and a coming-soon path.

## Tables
- `path_profile` (one per path): `last_reviewed_on`.
- `path_links`: owner's community links, `position` 1..10, `kind` in discord, telegram, whatsapp, github, youtube, link; unique `(path_id, position)`.
- `topic_profile` (one per node): `map_x`, `map_y` 0..2000, bilingual description.
- `topic_links`: `topic_id` comes after `after_topic_id`; no self link; index on `after_topic_id`.

## Rules
- Fork and milestone are `topics` rows (`kind` fork or milestone) at `step_position` 20 on the step they close, so the catalogue still counts only `kind = topic`.
- Map position is measured from the reading start edge (`map_x = 900 - x` of the Arabic prototype), so one layout mirrors; a node with no profile has null coordinates and the frontend lays it out.
- A link whose stored url is not valid https is dropped and logged by path slug; owner photo only through `media_url`.
- Nodes are ordered by step then position; `comes_after` follows the same order. A fixed number of queries for any number of topics.
- `available_levels` is 0 until the topic-panel feature replaces `levels.level_counts`.
- Seed: web-development (11 nodes, 3 links) and data-analysis (7 nodes, 1 link); mobile-development has no map.
