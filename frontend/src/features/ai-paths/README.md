# ai-paths

Admin page for AI path creation (roadmap item 28, ADR 0017). This folder so far holds the switch and the connection addresses; tokens and the call list come with the item's later features.

- Route `/admin/ai-paths` (`AiPathsPage`), admin sidebar item "AI path creation" (`PANEL_PATHS.admin.aiPaths`).
- `AiSwitch`: one `role="switch"` saved at once (announced in a status region, error toast on failure, `aria-disabled` while saving so focus stays); shows who changed it last.
- `ConnectBlock`: read-only MCP and REST addresses from the API (`dir="ltr"`), copy button with a "Copied" toast; when the clipboard is blocked the address is selected.
- API: `GET/PUT /api/admin/ai-paths/setting`. Hooks in `useAiSetting.ts`.
