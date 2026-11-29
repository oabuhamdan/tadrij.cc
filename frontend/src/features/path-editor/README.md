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

## Path links (feature `path-links`)
- Tab `?tab=links` shows `LinksTab`: add (up to 10), edit, move up or down, and remove community links, with a `LinksPreview` of the top of the visitor's map (first button filled in the kind's colour, label in the current language, "Button without text" when empty) and an empty note.
- Each row is a kind select (Discord, Telegram, WhatsApp, GitHub, YouTube, any link), a label in Arabic and in English (1 to 80 characters each) and an https url (`dir="ltr"`). `linkRules.ts` mirrors the server's rules (https only, no user-info or IP host, 2048 characters, the host must belong to the kind) and is the only place that decides a row is valid.
- Autosave: `useAutosave` (state machine in `autosave.ts`) sends the whole list through `useSaveLinks` (`PUT /api/owner/paths/{slug}/links`) 800 ms after the last change, only when every row is valid, one request at a time; a change still waiting is sent when the tab unmounts. `SaveStatus` is a `role="status"` live region ("Saving...", "Saved", "Could not save, try again", "Not saved yet: fix the marked fields first"). A saved list refreshes the overview so the header chip and counts stay true.
- Errors: a field shows its client error once touched; server `fields` (`links.2.url`) are mapped back to the row and cleared when that row is edited.
- Journey: `frontend/e2e/path-links.spec.ts` (Sara's path, links restored at the end).
