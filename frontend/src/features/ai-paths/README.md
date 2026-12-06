# ai-paths

Admin page for AI path creation (roadmap item 28, ADR 0017). This folder holds the switch, the connection addresses, the tokens block and the recent calls block.

- Route `/admin/ai-paths` (`AiPathsPage`), admin sidebar item "AI path creation" (`PANEL_PATHS.admin.aiPaths`).
- `AiSwitch`: one `role="switch"` saved at once (announced in a status region, error toast on failure, `aria-disabled` while saving so focus stays); shows who changed it last.
- `ConnectBlock`: read-only MCP and REST addresses from the API (`dir="ltr"`), copy button with a "Copied" toast; when the clipboard is blocked the address is selected.
- API: `GET/PUT /api/admin/ai-paths/setting`. Hooks in `useAiSetting.ts`.
- `TokensBlock`: lists tokens (label, prefix, status `Tag`, issued by, expiry, last used or never; first 50, newest first); "New token" is disabled with a hint while the switch is off and enables when it turns on. `NewTokenModal` (label up to 60, lifetime 7/30/60/90 days) hands the secret to `SecretModal` (read-only `dir="ltr"` field, copy, shown-once warning); the secret lives only in page state and the issue mutation has `gcTime: 0` and is reset, so it is never in the query cache, storage or URL. `RevokeModal` confirms, then a toast confirms; only active rows have Revoke.
- API: `GET/POST /api/admin/ai-paths/tokens`, `DELETE /api/admin/ai-paths/tokens/{id}`. Hooks in `useAiTokens.ts`. Errors `too_many_tokens`, `ai_paths_disabled`, `no_field` have their own messages.
- `CallsBlock`: "Recent calls", the audit of model calls (time, tool in words, outcome `Tag` created/listed/rejected/switch off, token label, the path title as a link to `/owner/editor?path=<slug>`); 20 per page, "Show more" loads the next page; loading, empty and error (retry) states. Labels and titles render as text.
- API: `GET /api/admin/ai-paths/calls?limit&offset` (table `ai_path_call`, ids only; no secret, IP or prompt). Hook in `useAiCalls.ts`.
