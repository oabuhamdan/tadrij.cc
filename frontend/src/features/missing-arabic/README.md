# missing-arabic (frontend)

The public page that lists every resource our live paths link to that exists only in English, so the community is motivated to write or record the Arabic version (user decision 2026-12-11). No design file exists: it reuses `SiteLayout`, `Card`, `ButtonLink`, `Button`, the loading, empty and error states and the tokens of the Sponsors page.

- Route: `/missing-arabic` (`MissingArabicPage`, back to Home). Linked from the footer (`MISSING_ARABIC_PATH` in `app/shell/sitePaths.ts`). Title and description for the server-rendered page are in `backend/app/seo/routes.py`; nginx routes the address to the API's page composer.
- Data: `GET /api/missing-arabic` (50 per page) through `useMissingArabic` (infinite query, "Show more"). `groupByPath` turns the flat, route-ordered rows into one card per path (a path split across pages joins up; Vitest).
- Page: h1, motivating intro, a "How to help" card with a "Write to us" button (only while the Contact section is visible), the count, then `PathGroupCard`s: the path title (links to the map), "Contribute to this path" (the path's contributions page, only while the community section is visible) and a row per resource with kind, title, step, depth, a link to the English source (new tab, https only through `safeHttpsUrl`) and a link to the topic page. States: loading, error with retry, empty.
- `EnglishOnlyBadge`: the small amber "English only" label that `roadmap-map/ResourceCard` draws for `language === "en"`; it links to this page with an accessible name that starts with its visible text.
- Strings: namespace `missing-arabic` (EN and AR). Journeys: `frontend/e2e/missing-arabic.spec.ts`.
