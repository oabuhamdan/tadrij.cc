# ai-paths

Admin page for AI path creation (roadmap item 28, ADR 0017). This folder holds the switch, the connection addresses and the tokens block; the call list comes with a later feature.

- Route `/admin/ai-paths` (`AiPathsPage`), admin sidebar item "AI path creation" (`PANEL_PATHS.admin.aiPaths`).
- `AiSwitch`: one `role="switch"` saved at once (announced in a status region, error toast on failure, `aria-disabled` while saving so focus stays); shows who changed it last.
- `ConnectBlock`: read-only MCP and REST addresses from the API (`dir="ltr"`), copy button with a "Copied" toast; when the clipboard is blocked the address is selected.
- API: `GET/PUT /api/admin/ai-paths/setting`. Hooks in `useAiSetting.ts`.
- `TokensBlock`: lists tokens (label, prefix, status `Tag`, issued by, expiry, last used or never; first 50, newest first); "New token" is disabled with a hint while the switch is off and enables when it turns on. `NewTokenModal` (label up to 60, lifetime 7/30/60/90 days) hands the secret to `SecretModal` (read-only `dir="ltr"` field, copy, shown-once warning); the secret lives only in page state and the issue mutation has `gcTime: 0` and is reset, so it is never in the query cache, storage or URL. `RevokeModal` confirms, then a toast confirms; only active rows have Revoke.
- API: `GET/POST /api/admin/ai-paths/tokens`, `DELETE /api/admin/ai-paths/tokens/{id}`. Hooks in `useAiTokens.ts`. Errors `too_many_tokens`, `ai_paths_disabled`, `no_field` have their own messages.
