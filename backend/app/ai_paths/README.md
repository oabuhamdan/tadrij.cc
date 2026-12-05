# ai_paths

Lets an admin allow an AI model to create draft paths (roadmap item 28, ADR 0017; glossary terms
**AI path token**, **AI-created path**). This folder so far holds the switch, the tokens and the call audit; the creation
routes, the MCP server and the call list are added by the item's later features.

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
- `GET /api/ai/fields?limit&offset` (bearer token; limit 1..100, default 100): `Page[{slug, name}]`.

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
