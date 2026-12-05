# ai_paths

Lets an admin allow an AI model to create draft paths (roadmap item 28, ADR 0017; glossary terms
**AI path token**, **AI-created path**). This folder holds the switch, the tokens, the call audit, path creation by REST, the MCP server
and the admin list of recent calls.

## Endpoints
- `GET /api/admin/ai-paths/setting` (admin): `{enabled, updated_at, updated_by (display name),
  mcp_url, api_url, scope}`. `mcp_url` and `api_url` are built from `PUBLIC_BASE_URL`.
- `PUT /api/admin/ai-paths/setting` (admin, CSRF, `admin-write` limit) `{enabled}`: same shape.
  No write and no log when the value is unchanged.

- `GET /api/admin/ai-paths/tokens?limit&offset` (admin; limit 1..50): tokens of all admins, newest
  first, `{id, label, prefix, scope, status, created_at, expires_at, last_used_at, revoked_at,
  issued_by}`.
- `POST /api/admin/ai-paths/tokens` (admin, CSRF, `admin-write` limit) `{label 1..60 one line,
  expires_in_days 1..90}`: 201 `{token, secret}`, `Cache-Control: no-store`. 409
  `ai_paths_disabled` while the switch is off, 409 `too_many_tokens` at 20 active tokens.
- `DELETE /api/admin/ai-paths/tokens/{id}` (admin, CSRF): 204, idempotent, 404 `token_not_found`;
  works while the switch is off.
- `GET /api/admin/ai-paths/calls?limit&offset` (admin; limit 1..50 default 20, offset 0..10000): `Page[{id, created_at,
  tool, outcome, token {id, label}|null, path {slug, title {ar, en}}|null}]`, newest first, two statements
  (`calls_service`); a revoked token keeps its label, a deleted token or path is `null`; no secret, hash, prefix or address.
- `GET /api/ai/fields?limit&offset` (bearer token; limit 1..100, default 100): `Page[{slug, name}]`.
- `POST /api/ai/paths` (bearer token, switch on, no CSRF token needed without a session cookie): body
  `{title, summary, field, topics[1..30]}`; each topic `{ref, kind, title, comes_after, levels[0..3]}`,
  each level `{summary, hours, checklist, resources[0..8]}` (level `i` is depth `i+1`, resources are the
  editor's `ResourceBody`). 201 `{path {slug, title, status: "draft"}, topics [{ref, slug}], editor_url}`.
  Errors: 422 `validation_error`, `unknown_ref`, `no_levels`, `too_many_resources` (150 per call) and the
  topic and resource service codes (`needs_parent`, `invalid_url`, ...) with `fields` keys such as
  `topics.2.levels.0.resources.1.url`; 409 `needs_trainer_profile`; 403 `ai_paths_disabled`.
- `POST /api/mcp` (bearer token): the MCP server, see "Connect an MCP client". `GET` is 405 with
  `Allow: POST`. A request with an `Origin` that is neither a configured CORS origin nor the server's own
  is 403 `forbidden_origin`; no `Origin` is fine.

## Connect an MCP client
- URL `https://<host>/api/mcp` (shown on the admin page), header `Authorization: Bearer tdj_...` (a token the admin issued
  with the switch on). Transport: Streamable HTTP, JSON only, stateless (no `Mcp-Session-Id`, no SSE, no batches).
- Versions `2025-06-18` and `2025-03-26`; any other asked version is answered with `2025-06-18`. Methods `initialize`,
  `ping`, `tools/list`, `tools/call`; notifications get 202 with no body.
- Tools: `list_fields` (no arguments) and `create_path` (input schema = the JSON schema of `AiPathCreateBody`, the
  REST body). Both call the REST services (`fields_service`, `create_service`), so results are identical.
- Switch off: `initialize`, `ping` work, `tools/list` is empty, `tools/call` is 403 `ai_paths_disabled` (audited).
- Errors: bad token 401 `invalid_token`, over the per-token limit 429 (shared with REST), bad JSON 400 `-32700`,
  invalid message 400 `-32600`, unknown method `-32601`, unknown tool or bad params `-32602`. A tool that refuses
  (invalid arguments, business rule) is a normal result with `isError: true` and text `{code, message, fields}`
  (`fields` keys are positions such as `topics.2.levels.0.resources.1.url`), audited `rejected`.
- Modules: `mcp.py` is the protocol (no HTTP types), `mcp_tools.py` the two tool definitions and their descriptions,
  `router.py` the HTTP glue (origin check, body read, status).

## Tables
- `ai_path_setting(id = 1, enabled, updated_at, updated_by_account_id)`: one row inserted by the
  migration `202612051000_ai-paths` with `enabled = false`.

- `ai_token(admin_account_id, label, token_hash, token_prefix, scope, created_at, expires_at,
  last_used_at, revoked_at, revoked_by_account_id)`: only the SHA-256 of the secret is stored.
- `ai_path_call(token_id, path_id, tool, outcome, created_at)`: the audit, ids only.

## Rules
- Off by default; read from the table on every call (`settings_service.is_enabled`), no cache.
- A change logs `admin.ai_paths_changed enabled= actor=` (ids only).
- The secret is `tdj_` + 32 random url-safe bytes, returned once by the issue response.
- Issuing makes a minimal trainer profile (named after the account, no role granted, `trainers.listed = false`) when the
  admin has none, because an AI-created path is owned by the issuer's profile (ADR 0005, 0017).
- `auth.require_ai_token` (access policy of every model route): a valid, unexpired, unrevoked
  token whose issuer is still an admin, else one generic 401 `invalid_token` with
  `WWW-Authenticate: Bearer`; then 429 above `AI_PATHS_PER_MINUTE` per token; the session cookie
  is never read. `auth.ensure_enabled(tool)` answers 403 `ai_paths_disabled` and audits it.
  Order: 401, 429, 403. `last_used_at` is stamped at most once a minute.
- `audit.record_call` writes the `ai_path_call` row and commits at once (callers roll back
  failed work first) and logs `ai.call token= tool= path= outcome=`; no prompt, model or address.
- `trainers.listed` (added by this item's migration, default true) hides that profile: the public trainer list, page, sitemap, SEO trainer page and share image answer as if it did not exist. Admin screens (owner picker) still list it.
- `create_service.create_path` writes the path with `admin_paths.service.create_path` (always a draft), sets the
  owner to the issuing admin's trainer profile, then the editor's `topics_service`, `levels_service` and
  `resources_service` per item, so every editor rule applies. It runs inside a savepoint: any `ApiError` rolls
  the whole path back, is audited as `rejected` and re-raised with its `fields` keys prefixed by the position in
  the call. A call has no key for status, owner, audience, hours, cover, links, positions or contributions.
  Body shape errors (a pydantic 422) are answered before the service runs and are not audited.
