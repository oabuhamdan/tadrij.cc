# site

The data the shell (navbar, footer, phone menu, panel side menu) needs on every page. No tables, no migration, no seed.

| Endpoint | Access | Response |
|---|---|---|
| `GET /api/site` | public | 200 `{"contact_email": str, "brand": {"name": {ar, en}, "tagline": {ar, en}, "mark": str}, "public_base_url": str, "legal_reviewed": bool, "ga_measurement_id": str}` from `CONTACT_EMAIL`, `BRAND_*`, `PUBLIC_BASE_URL`, `LEGAL_REVIEWED`, `GA_MEASUREMENT_ID` (empty string means analytics is off; ADR 0013). `Cache-Control: public, max-age=300` (the only API route that overrides `no-store`). |
| `GET /api/viewer` | public | 200 `{"viewer": null}` for anyone not signed in, else `{"viewer": {"display_name": str (1..80), "panels": ["student" \| "owner" \| "admin"]}}`. `Cache-Control: no-store`. |

Other methods: 403 `csrf_failed` without a CSRF token (checked first), 405 `method_not_allowed` with one.

Rules:
- The viewer carries only what the shell shows: no email, id or role internals (`extra="forbid"`, so the OpenAPI schema has exactly two properties).
- `panels` is normalised to each panel once, in the order student, owner, admin (design note `s_panels`: menus list only the panels a person has).
- The brand and verification settings are validated in `Settings` (see `app/seo/README.md`); a bad token or an over-long brand text refuses start.
- `CONTACT_EMAIL` (settings): 3..254 chars, one `@`, non-empty local part, dotted domain. Production refuses the dev default `contact@tadrij.example` and any address on `example.com`/`.net`/`.org` or a `.example` domain.

Module interface: `service.site_info(settings) -> SiteInfo`; `service.current_viewer(request, session) -> Viewer | None` (delegates to `app.auth.service.viewer_for`, which resolves the `tadrij_session` cookie); `schemas.Panel` (`StrEnum`) for item 3 to reuse.

Files: `router.py` (HTTP only), `service.py`, `schemas.py` (`Panel`, `SiteInfo`, `Viewer`, `ViewerOut`). Tests: `tests/test_site.py`.
