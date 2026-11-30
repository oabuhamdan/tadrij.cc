# owner-panel (frontend)

Shared pieces of the path owner's panel, reused by the editor (item 15), the overview (item 14) and the review queue (item 17). No routes of its own.

- `useOwnerPaths(enabled)`: `GET /api/owner/paths` (key `owner-paths`); enable it only for a viewer with the `owner` panel.
- `PathPicker`: a select of owned paths, drawn only when there are two or more.
- `OwnerPanelPage({active, back?, crumb?, badges?, children})` (for items 14, 15 and 17): wraps the page in the owner `PanelLayout` (`active` is the sidebar item, `back` and `crumb` the optional back link and breadcrumb, `badges` the side menu's counts; the shell guard handles visitor and student) and calls `children(slug)` for the chosen path. Use it as `<OwnerPanelPage active="editor">{(slug) => <Page key={slug} slug={slug} />}</OwnerPanelPage>`; key the child by `slug` so its state resets on a path switch.
- Path choice (`chooseSlug`, Vitest): `?path=<slug>` (default the first owned path; an unknown slug falls back to it; an admin who owns nothing gets the requested well-formed slug, so the owner pages open for any path); the picker is drawn above the children. It owns the loading, error (retry) and "you own no path" states (an admin owning nothing gets 403: the empty state unless `?path=` names a path), so `children` only runs with a slug.
- Switching path in the picker drops `?topic` and `?level` (they belong to the previous path) and keeps other params such as `?tab`.
- Strings: namespace `owner-panel`.
- Admin entry (admin-content, feature 5): an admin without the owner panel (`isAdminOutsideOwnerPanel`) gets `AdminPathFrame` instead of the picker. The path is `?path=` (`chooseSlug([], …, true)`); `GET /api/owner/paths` is never sent. Back link "Paths and owners" (`/admin/paths`), crumb the path title (`useAdminPathTitle`, the editor overview call and cache key), no `?path=` or a malformed one shows "Choose a path from Paths and owners" with that link, an unknown slug shows the error state with the server's 404 message. An admin who also owns paths keeps the picker and the page's own back link.
