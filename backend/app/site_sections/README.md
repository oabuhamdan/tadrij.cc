# site_sections

Which public sections show (roadmap item 25, ADR 0015, glossary term **Public section**). An admin
switches sections on or off (on/off only; the menu order is the stored `position`, fixed by the migration). No deploy, no per-process cache: every call reads the seven-row table, so a change applies on the next request.

## Endpoints
- `GET /api/site/sections` (public, `Cache-Control: no-store`): `{items: [{key, visible}] (all
  seven, effective), nav: [keys]}` (visible menu keys by position). No actor, no timestamps.
- `GET /api/admin/site-sections` (admin): `{items: [{key, visible, effective, locked, in_menu,
  requires, position, updated_at, updated_by (display name)}]`, menu keys by position then
  `community`.
- `PUT /api/admin/site-sections/{key}` (same guards) `{visible}`: 404 `section_not_found`, 409
  `section_locked` (roadmaps), no write and no log when unchanged.

## Effect
`service.hidden_sections` gives the effective hidden set. Only the server-rendered pages and `sitemap.xml` of `seo` honour it (404 for visitors). The public JSON API is not gated (hidden content is not secret).

## Rules
- `calendar` is effectively hidden while `live` is; `roadmaps` is never hidden.
- Table `site_section(key PK, visible, position, updated_at, updated_by_account_id)` with checks for
  the seven keys, `key <> 'roadmaps' OR visible` and `position BETWEEN 1 AND 20`. Migration
  `202612031000_site-sections` inserts the rows (Courses and Live hidden).
- Seed: with `MASAR_NOW` set every section is visible; otherwise it changes nothing.
- Logs: `admin.site_section_changed section= visible= actor=`
  (ids only).
