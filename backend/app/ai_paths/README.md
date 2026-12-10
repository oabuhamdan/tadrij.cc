# ai_paths

Lets an admin allow an AI model to create draft paths (roadmap item 28, ADR 0017; glossary terms
**AI path token**, **AI-created path**). This folder holds the switch, the tokens, the call audit, path creation by REST, the MCP server
and the admin list of recent calls.

## Endpoints
- `GET /api/admin/ai-paths/setting` (admin): `{enabled, updated_at, updated_by (display name),
  mcp_url, api_url}`. `mcp_url` and `api_url` are built from `PUBLIC_BASE_URL`.
- `PUT /api/admin/ai-paths/setting` (admin, CSRF, `admin-write` limit) `{enabled}`: same shape.
  No write and no log when the value is unchanged.

- `GET /api/admin/ai-paths/tokens?limit&offset` (admin; limit 1..50): tokens of all admins, newest
  first, `{id, label, prefix, scopes, status, created_at, expires_at, last_used_at, revoked_at,
  issued_by}`.
- `POST /api/admin/ai-paths/tokens` (admin, CSRF, `admin-write` limit) `{label 1..60 one line,
  expires_in_days 1..90, scopes 1..4 distinct of paths:create|edit|publish|all, default
  create only}`: 201 `{token, secret}`, `Cache-Control: no-store`. 409
  `ai_paths_disabled` while the switch is off, 409 `too_many_tokens` at 20 active tokens.
- `DELETE /api/admin/ai-paths/tokens/{id}` (admin, CSRF): 204, idempotent, 404 `token_not_found`;
  works while the switch is off.
- `GET /api/admin/ai-paths/calls?limit&offset&outcome&tool&token` (admin; limit 1..50 default 20, offset 0..10000;
  optional exact filters `outcome` (created, listed, changed, rejected, denied, disabled), `tool` (any of the 17 tool
  names) and `token` (id >= 1), unknown values are 422): `Page[{id, created_at, tool, outcome, token {id, label,
  scopes}|null, path {slug, title {ar, en}}|null, status_before|null, status_after|null, target|null}]`, newest
  first, two statements (`calls_service`); status columns are set only when the status moved, `target` only for
  finer targets such as `topic:<slug>`; a revoked token keeps its label and scopes, a deleted token or path is
  `null`; no secret, hash, prefix, address or user text.
- `GET /api/ai/fields?limit&offset` (bearer token; limit 1..100, default 100): `Page[{slug, name}]`.
- `GET /api/ai/owners?limit&offset` (any token; limit 1..100 default 100, offset 0..10000): `Page[{slug, name}]`, the
  trainer profiles in the admin owner-options order; no email, account id or `has_account`. Audit `listed`.
- `GET /api/ai/paths?status&limit&offset` (any token; status draft|coming_soon|live, limit 1..50 default 20): `Page[{slug,
  title, status, field, created_by_ai, topics, go_live {ready, missing}}]` in `display_order, slug`, within the token's
  reach (AI-created paths, all with `paths:all`; `total` counts only those). Three statements whatever the rows.
- `GET /api/ai/paths/{slug}` (any token): the whole path `{slug, title, summary, status, field, audience, hours,
  cover_url, owner, backup_owner ({slug, name}), last_reviewed_on, created_by_ai, go_live {ready, missing, advice},
  links, topics [{slug, kind, title, comes_after [slugs], from_depth, map_x, map_y (base position), levels [LevelEdit], positions [{depth, map_x, map_y}]}], editor_url}`. Levels and
  resources are the editor's `LevelEdit` and `ResourceEdit` (resource `id` included), read in a fixed number of
  statements however many topics. 404 `path_not_found` for an unknown, malformed or out-of-reach slug (one body).
- `POST /api/ai/paths` (bearer token, switch on, no CSRF token needed without a session cookie): body
  `{title, summary, field, topics[1..30]}` plus optional `audience`, `hours {essentials, practitioner, mastery}` (1..2000,
  not decreasing; 422 `invalid_hours`), `cover_url` (media key or https url on a media host) and `links` (0..10, the
  editor's `PathLinkEdit`; 422 `invalid_url` / `link_host_mismatch` at `links.N.url`), written by the admin and editor
  services in the same transaction so an AI-created draft can go live; status, owner and review date stay 422. Every
  limit in the JSON schema is the real one (`app/core/schema_limits.py`); each topic `{ref, kind, title, comes_after, levels[0..3]}`,
  each level `{summary, hours, checklist, resources[0..8]}` (level `i` is depth `i+1`, resources are the
  editor's `ResourceBody`). 201 `{path {slug, title, status: "draft"}, topics [{ref, slug}], editor_url}`.
  Errors: 422 `validation_error`, `unknown_ref`, `no_levels`, `too_many_resources` (150 per call) and the
  topic and resource service codes (`needs_parent`, `invalid_url`, ...) with `fields` keys such as
  `topics.2.levels.0.resources.1.url`; 409 `needs_trainer_profile`; 403 `ai_paths_disabled`.
- `PATCH /api/ai/paths/{slug}` (`paths:edit`, bearer, within reach): any of `title`, `summary` ({ar, en}), `field` (a
  `list_fields` slug), `audience`, `hours`, `cover_url` (null clears), `owner` and `backup_owner` (a `list_owners` slug, null
  clears) and `reviewed_on`; at least one key, no `status`, unknown keys and null for the other keys are 422. Runs
  `admin_paths.update_service.update_path` (the admin screen's rules: `backup_without_owner`, `backup_same_as_owner`,
  `invalid_hours`, `invalid_review_date`, 404 `trainer_not_found`, `field` `invalid_choice`, 409 `path_incomplete` on a live
  path) and returns the path-level part of `get_path` (`AiPathHeader`). Any trainer profile of `list_owners` may be named, as
  on the admin screen. Audit `changed` with the path id and `target` = the sorted field names; a refusal audits `rejected`.
- `PUT /api/ai/paths/{slug}/links` (`paths:edit`, within reach) `{links}` (0..10, the editor's `PathLinkEdit`): replaces all
  through `links_service.replace_links` (422 `invalid_url`, `link_host_mismatch` at `links.N.url`); returns `{links}`. Audit
  target `links`. An out-of-reach or unknown slug is 404 `path_not_found` (audited `rejected` without a path id).
- Content edits (`paths:edit`, within reach; the editor's bodies and answers, `topic` and `comes_after` are topic slugs as
  `get_path` returns them; `depth` 1..3; a deleted answer is 204 on REST and `{deleted: target}` over MCP):
  `POST /api/ai/paths/{slug}/topics` (201 `EditorNode`), `PATCH .../topics/{topic}` (title, `comes_after`, `from_depth`;
  returns every node), `DELETE .../topics/{topic}`, `PUT .../topics/{topic}/levels/{depth}` (`LevelEdit`; the checklist is
  replaced whole), `DELETE` the same, `POST .../levels/{depth}/resources` (201 `ResourceEdit`), `PUT` and `DELETE`
  `.../resources/{resource_id}`, `PUT .../topics/{topic}/positions/{depth}` (`AiPositionBody`: `map_x`, `map_y` 0..2000, or both
  null to clear that depth; answers the editor's `EditorNode`, audit target `topic:<slug>/position:<depth>`). Tools: `create_topic`, `update_topic`, `delete_topic`, `put_level`, `delete_level`, `put_position`,
  `create_resource`, `replace_resource`, `delete_resource` (input = the body plus `slug`, `topic`, `depth`, `id`).
- `POST /api/mcp` (bearer token): the MCP server, see "Connect an MCP client". `GET` is 405 with
  `Allow: POST`. A request with an `Origin` that is neither a configured CORS origin nor the server's own
  is 403 `forbidden_origin`; no `Origin` is fine.

## Connect an MCP client
- URL `https://<host>/api/mcp` (shown on the admin page), header `Authorization: Bearer tdj_...` (a token the admin issued
  with the switch on). Transport: Streamable HTTP, JSON only, stateless (no `Mcp-Session-Id`, no SSE, no batches).
- Versions `2025-06-18` and `2025-03-26`; any other asked version is answered with `2025-06-18`. Methods `initialize`,
  `ping`, `tools/list`, `tools/call`; notifications get 202 with no body.
- Tools by scope: reads `list_fields`, `list_owners`, `list_paths`, `get_path` (any token), `create_path`
  (`paths:create`), `update_path` and `set_path_links` (`paths:edit`; input schema = the REST body plus a required `slug`, so
  the tool and the route share one validation). The descriptions say that `meta` is the duration or format beside a resource title, that the closest
  `field` is fine when none fits exactly (never an invented slug), and that a resource `url` may repeat across
  resources, levels and topics (the server has no uniqueness rule).
- Tools: `list_fields`, `list_owners`, `list_paths`, `get_path` (reads, any token; arguments as the REST queries and
  slug) and `create_path` (input schema = the JSON schema of `AiPathCreateBody`, the REST body). Each calls the
  service of its REST route (`fields_service`, `read_service`, `create_service`), so results are identical
  (`structuredContent` equals the REST body). A `get_path` outside reach is `isError` with `path_not_found`.
- Switch off: `initialize`, `ping` work, `tools/list` is empty, `tools/call` is 403 `ai_paths_disabled` (audited).
- Errors: bad token 401 `invalid_token`, over the per-token limit 429 (shared with REST), bad JSON 400 `-32700`,
  invalid message 400 `-32600`, unknown method `-32601`, unknown tool or bad params `-32602`. A tool that refuses
  (invalid arguments, business rule) is a normal result with `isError: true` and text `{code, message, fields}`
  (`fields` keys are positions such as `topics.2.levels.0.resources.1.url`), audited `rejected`.
- Modules: `mcp.py` is the protocol (no HTTP types), `mcp_tools.py` the tool definitions and their descriptions,
  `router.py` the HTTP glue (origin check, body read, status).

## Tables
- `ai_path_setting(id = 1, enabled, updated_at, updated_by_account_id)`: one row inserted by the
  migration `202612051000_ai-paths` with `enabled = false`.

- `ai_token(admin_account_id, label, token_hash, token_prefix, scopes varchar[], created_at, expires_at,
  last_used_at, revoked_at, revoked_by_account_id)`: only the SHA-256 of the secret is stored.
- `ai_path_call(token_id, path_id, tool, outcome, status_before, status_after, target, created_at)`: the audit,
  ids and words only.
- `ai_created_path(path_id PK, token_id, created_at)`: the paths a model created, the reach of a token without
  `paths:all` (migration `ai-paths-full`; backfilled from item 28's audit rows).

## Rules
- Off by default; read from the table on every call (`settings_service.is_enabled`), no cache.
- A change logs `admin.ai_paths_changed enabled= actor=` (ids only).
- The secret is `tdj_` + 32 random url-safe bytes, returned once by the issue response.
- Issuing makes a minimal trainer profile (named after the account, no role granted, `trainers.listed = false`) when the
  admin has none, because an AI-created path is owned by the issuer's profile (ADR 0005, 0017).
- `auth.require_ai_token` (access policy of every model route): a valid, unexpired, unrevoked
  token whose issuer is still an admin, else one generic 401 `invalid_token` with
  `WWW-Authenticate: Bearer`; then 429 above `AI_PATHS_PER_MINUTE` per token; the session cookie
  is never read. `auth.check_enabled` answers 403 `ai_paths_disabled` and audits it.
  Order: 401, 429, 403 switch, 403 scope, write limit (429). `last_used_at` is stamped at most once a minute.
- `audit.record_call` writes the `ai_path_call` row and commits at once (callers roll back
  failed work first) and logs `ai.call token= tool= path= outcome=`; no prompt, model or address.
- `trainers.listed` (added by this item's migration, default true) hides that profile: the public trainer list, page, sitemap, SEO trainer page and share image answer as if it did not exist. Admin screens (owner picker) still list it.
- `create_service.create_path` writes the path with `admin_paths.service.create_path` (always a draft), sets the
  owner to the issuing admin's trainer profile, then the editor's `topics_service`, `levels_service` and
  `resources_service` per item, so every editor rule applies. It runs inside a savepoint: any `ApiError` rolls
  the whole path back, is audited as `rejected` and re-raised with its `fields` keys prefixed by the position in
  the call. A call has no key for status, owner, audience, hours, cover, links, positions or contributions.
  Body shape errors (a pydantic 422) are answered before the service runs and are not audited.

## Scopes and reach (item 29, ADR 0018)
- A token holds 1 to 4 distinct scopes chosen at issue and never changed: `paths:create`, `paths:edit`,
  `paths:publish`, `paths:all` (`all` only widens reach and needs edit or publish, else 422 `fields.scopes`,
  rules in `scope_rules.py`). Tokens of item 28 were migrated to `{paths:create}`.
- `scopes.TOOL_SCOPE` is the one table of tool to scope (`None` = any valid token, i.e. a read). REST routes
  declare `scopes.require_scope(tool)` (switch, then scope, then the write limit); MCP `tools/list` shows only the
  allowed tools and `tools/call` of another is HTTP 403 `insufficient_scope`, audited `denied`. A tool or route
  missing from the table is refused; a test iterates the registry and the routes.
- Write limit: `AI_PATHS_WRITES_PER_MINUTE` (1..600, default 30) per token, shared by REST and MCP, in bucket
  `ai-token-write`; reads and denied calls are not counted; over it is 429 `rate_limited`.
- `scopes.reach(session, caller, slug)`: with `paths:all` any path; otherwise only a path in `ai_created_path`.
  A malformed, unknown or out-of-reach slug is one 404 `path_not_found`.
- `scopes.audited_write(...)`: runs a write in a savepoint; success audits `changed` (or `created`) with the path
  id, target and, for `create_path` and `set_path_status`, the status before and after; an `ApiError` rolls the
  savepoint back and audits `rejected`. `create_path` also writes its `ai_created_path` row in that savepoint.
- Audit `target` is a slug, depth, id or field names (at most 120 characters), never user text.
- What is audited `rejected`: refusals raised by the services and every MCP argument error. A REST body that fails
  schema validation (for example `{"status":"live"}`) is a 422 answered by the framework before the service runs and is
  not audited, same as `create_path`.
- Owner assignment mirrors the admin form: a token with `paths:edit` plus `paths:all` can set or clear `owner` and
  `backup_owner` of any path, including a live path owned by a person.
- What is audited `rejected`: refusals raised by the services and every MCP argument error. A REST body that fails
  schema validation (for example `{"status":"live"}`) is a 422 answered by the framework before the service runs and is
  not audited, same as `create_path`.
- Owner assignment mirrors the admin form: a token with `paths:edit` plus `paths:all` can set or clear `owner` and
  `backup_owner` of any path, including a live path owned by a person.
- Migration `ai-paths-full` downgrade loses data: `ai_path_call` rows the old checks cannot hold (new outcomes or
  tools) are deleted, and tokens without `paths:create` are revoked; `ai_created_path` is dropped.
- Known gap: `audited_write` audits only `ApiError`; an unexpected exception (such as `IntegrityError`) is a 500
  with no audit row.

## Read tools (item 29, ADR 0018)
- `read_service.py` holds the three reads, `read_schemas.py` their shapes. They reuse `admin_paths.service`
  (owner options, the admin row, `go_live`) and the editor's `levels_service.read_levels_of` (a batched version of
  the editor's own level read, so a model sees exactly what the editor GET returns), `links_service.read_links`.
- List reads filter with `scopes.restrict_to_reach`; `get_path` calls `scopes.reach` first, so out of reach is the
  same 404 as unknown. No admin or user email, account id or password data is selected; owners show slug and name.
- Each read is audited `listed` (`get_path` with the path id); a 404 is not audited.

## Edit tools (item 29, ADR 0018)
- `status_service.py` runs `PUT /api/ai/paths/{slug}/status` and the MCP tool `set_path_status` (`paths:publish`): body `{status: draft|coming_soon|live}`, answer `{slug, status, previous_status, go_live}`. It reuses `admin_paths.update_service.update_path`, so going live has one definition (409 `path_incomplete` naming `owner`, `audience`, `hours`; `published_at` and the review date as in the admin page). Reach is as for edits (`paths:all` reaches human-made paths). Setting the status a path already has writes nothing but is audited `changed` with the same status before and after; a refusal is audited `rejected` with the status before.
- `edit_path_service.py` runs `update_path` and `set_path_links` for the router and the MCP tools: `scopes.reach`, then
  `scopes.audited_write` around the admin update or the editor's `replace_links`; `edit_schemas.py` holds `AiPathUpdateBody`.
- Refusals (404, 409, 422) roll back to the savepoint, so a refused call changes nothing; MCP returns them as `isError`.

## Publish limits (item 29, ADR 0018)
- Switching the AI setting off does not unpublish anything: paths already live stay live.
- An edit-capable token can edit a live path through the same services as the path editor, including deleting its last topic; `go_live` reports that only as advice.
- `set_path_status` locks the path row before it reads the status, so the idempotence shortcut and the audit `before` never see a stale status.

## Content edit tools (item 29, ADR 0018)
- `edit_content_service.py` runs the path editor's `topics_service`, `levels_service` and `resources_service` unchanged:
  `scopes.reach_for_write` (404 `path_not_found` before anything else), then `audited_write` around the editor call, so every
  editor rule and code (`would_cycle`, `step_full`, `too_many_topics` 60, `level_order`, `too_many_resources` 20,
  `invalid_url`, `url_not_allowed`, `both_languages`, the delete guards `*_has_followers|progress|contributions`) comes
  through with its status and a refused call changes nothing. Topic, level and resource are looked up inside the reached
  path, so an id of another path is 404 `topic_not_found` or `resource_not_found`.
- Audit: tool = the action, outcome `changed` (a delete is `changed` too, its tool is `delete_*`), target `topic:<slug>`,
  `topic:<slug>/level:<depth>`, `topic:<slug>/level:<depth>/resource:<id>` (a created topic or resource names the new one;
  a text that is not a slug is stored as `topic:invalid`).
- `edit_content_schemas.py` holds the path parameters (`PathSlug`, `TopicSlug`, `Depth`, `ResourceId`) shared by the routes
  (`edit_content_router.add_content_routes`, declared on the feature router) and the tools; a tool's input schema is the
  editor's body schema plus those names. The delete tools have `destructiveHint` and say so in their description.
- Not offered: reordering resources (delete and recreate), out of scope; per-depth map positions are set with `put_position`.

## Full control (user decision 2026-12-10)
- New tokens hold every scope by default (the chooser can still narrow one) and migration `ai-full-control` widened the existing ones; owners can be changed again by `update_path` and `list_owners`. Rate limits default to 300 calls and 300 writes per token per minute (up to 6000).

## Resource language (user decision 2026-12-11)
- A resource body (`create_resource`, `replace_resource`, and the resources inside `create_path`) takes an optional `language`: `ar` (default) or `en` for material that exists only in English; a project is always `ar`. `replace_resource` replaces everything, so an omitted `language` becomes `ar`; the tool description says so. `get_path` returns `language` on every resource. English-only resources get a badge and appear on the public "Missing in Arabic" page (`missing_arabic`).
