# site-sections

Lets an admin switch public sections on or off (roadmap item 25, ADR 0015) and makes the site follow.

- Route `/admin/sections` (`AdminSectionsPage`): one switch per section; Roadmaps is locked on; Calendar notes when Live hides it. Saves at once, announces the change, error toast on failure.
- `useSiteSections()` reads `GET /api/site/sections`: `menu` (visible menu sections in order; empty while loading, the six defaults on error) and `isVisible(key)`.
- `gatedRoute(path, section, load)` wraps a page route: a hidden section shows the not-found page to everyone except admins and never mounts the page.
- Users of the hook: `SiteHeader`, `PhoneMenu`, `SiteFooter` (links), home page (community block, contribute FAQ question, trainers number, contact FAQ line).
- API: `GET/PUT /api/admin/site-sections[/{key}]`. No reordering, no banner (simplified scope).
