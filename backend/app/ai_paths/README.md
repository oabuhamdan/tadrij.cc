# ai_paths

Lets an admin allow an AI model to create draft paths (roadmap item 28, ADR 0017; glossary terms
**AI path token**, **AI-created path**). This folder so far holds the switch; tokens, the creation
routes, the MCP server and the call list are added by the item's later features.

## Endpoints
- `GET /api/admin/ai-paths/setting` (admin): `{enabled, updated_at, updated_by (display name),
  mcp_url, api_url, scope}`. `mcp_url` and `api_url` are built from `PUBLIC_BASE_URL`.
- `PUT /api/admin/ai-paths/setting` (admin, CSRF, `admin-write` limit) `{enabled}`: same shape.
  No write and no log when the value is unchanged.

## Tables
- `ai_path_setting(id = 1, enabled, updated_at, updated_by_account_id)`: one row inserted by the
  migration `202612051000_ai-paths` with `enabled = false`.

## Rules
- Off by default; read from the table on every call (`settings_service.is_enabled`), no cache.
- A change logs `admin.ai_paths_changed enabled= actor=` (ids only).
