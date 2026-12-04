# my_roadmap

A student's progress on one path (roadmap item 7, feature `level-progress`): completed levels, the branch chosen at each fork, node unlocking, percent toward the target depth and the "Continue" target. Design notes `n_depth`, `n_unlock`, `n_S03`.

## Endpoints (signed-in account; always the session's)
- `GET /api/me/paths/{slug}/progress` -> `{target, effective_target, percent, nodes[{slug, state, completed_depths, counted}], forks[{fork, chosen, branches}], next}`. `target` is null when none saved; `effective_target` is then Essentials.
- `PUT /api/me/paths/{slug}/topics/{topic}/levels/{depth}`: complete a level (idempotent; keeps the first `completed_at`). 404 `topic_not_found`, 404 `level_not_found`, 409 `topic_locked`, 409 `previous_level_missing`.
- `DELETE` same address: undo (idempotent). 409 `later_level_done`, 409 `next_topic_started`.
- `PUT /api/me/paths/{slug}/forks/{fork}/choice` body `{topic}`: choose or change the branch. 404 `topic_not_found` (not a fork), 409 `fork_locked`, 422 `fields.topic = invalid_choice`.
- All answer the new `Progress`. `depth` is `essentials|practitioner|mastery` (422 otherwise). 401 `not_signed_in`, 403 `csrf_failed` on writes, 404 `path_not_found` for a malformed, unknown, draft or coming-soon path.

- `GET /api/me/roadmap` -> `{slug: string | null}` (feature `my-map`, `current_path.py`): the live path of the account's latest `path_target.updated_at`, else the first live path by `(display_order, slug)`, else null. Targets on paths no longer live are skipped. 401 `not_signed_in`. Two queries at most.

## Tables
- `level_completion`: PK `(account_id, topic_id, depth 1..3)`, `completed_at`; index on `topic_id`.
- `fork_choice`: PK `(account_id, fork_topic_id)`, `chosen_topic_id`, `updated_at`; indexes on both topic columns; chosen differs from fork.

## Rules (`unlocking.py`, pure)
- A topic is `done` when its Essentials is complete; a fork when chosen; a milestone when everything it needs is done. A node is `available` when every needed predecessor is done, else `locked`. Deeper levels never block the next topic.
- Needed predecessors skip nodes only on an unchosen branch; with no choice the first branch counts.
- Percent: per counted topic `cap = min(target, written levels)`; done levels up to `cap` over the sum of caps, half rounded up; 0 with nothing to count.
- Next: first counted unlocked node in route order that is unfinished at the target (a fork without choice, or the first missing level).
- Undo is refused when a deeper level is complete or a later node has a completion or choice. Changing a choice deletes nothing.
- The service reads with a fixed six queries; seed (`seed.py`, not in production) gives `nour@tadrij.example` the design's sample progress.

## Depth maps (feature depth-maps)
- The learner's effective target decides the graph (`PathGraph.at_depth`): a topic with `from_depth` above it is hidden, not counted in the percent, never blocks the next node (its predecessors connect to its successors) and cannot get a level (409 `topic_not_at_depth`).
- `Progress.nodes[].hidden` marks those topics; they stay in the list, completions are kept and still returned. Raising the target shows new topics as `available` or `locked` by the normal unlock rule and recomputes the percent.
- Dashboard, progress card and the owner students view call the same `unlocking` functions, so they agree.
