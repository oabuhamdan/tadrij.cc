# path-editor (frontend)

The owner's Path editor (O03), roadmap item 15. Backend in `backend/app/path_editor/`; the path list, picker and guard come from `features/owner-panel/`.

## Page frame (feature `editor-shell`)
- Route `/owner/editor` (`routes.tsx`, lazy `PathEditorPage`) inside `OwnerPanelPage` (owner `PanelLayout`, active `editor`, back to `/owner`). A visitor or student sees the shell's panel guard; an owner of no path sees "You do not own a path yet".
- Address state: `?path=<slug>` (owned paths; the picker shows only with two or more) and `?tab=content|links` (default content, replace-style navigation). `?topic` and `?level` are reserved for the topic and level features.
- Data: `GET /api/owner/paths/{slug}/editor` through `usePathEditor` (key `["path-editor", slug]`; later features invalidate it after each write); `POST .../publish` through `usePublish` (refetches the overview, toast "Changes published, students see them now").
- Header: `ReadinessRing` (`readiness_percent`), `SaveChip` (`role="status"`: "Unpublished changes" or "Published" plus the last publish date from `last_published_on`), `PublishButton` (disabled with a described hint unless the path is `live`), `EditorStats` (the four real counts; the last two turn amber above zero). "Save as draft" is not built (ADR 0008).
- `EditorTabs`: `role="tablist"` with counts (topics, links), arrow keys switch, `TabPanel` shows a read-only list until the topic map and links features land.
- States: loading, error with retry on both the path list and the overview.
- Strings: namespace `path-editor` (`editor.*`, `header.*`, `save.*`, `stats.*`, `tabs.*`).
- Journey: `frontend/e2e/path-editor.spec.ts`.
