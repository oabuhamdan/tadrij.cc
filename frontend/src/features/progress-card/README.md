# progress-card (frontend)

Opt-in public progress card (roadmap item 23, feature `progress-card`; backend in
`backend/app/progress_share/README.md`, glossary "Progress card").

## Route
`/p/:token` (also `/en/p/:token`): `ProgressCardPage`, a public page with `noindex`. Shows the headline
("<first name> reached <level> in <path>", or the percent before a completed level), the field, a
`Start this path` link, `PageShareMenu` and the note that only a first name is shown. Skeleton while
loading; a 404 (`card_not_found`: unknown, malformed or turned off) shows "not available" with a link
to Roadmaps; any other failure shows an error with retry. The hook never caches (`gcTime: 0`) so a
revoked card shows as unavailable at once.

## Panel
`ShareProgressPanel` (mounted in `my-roadmap/MyRoadmapPage` under the path header, one line): a
switch, off by default, with a plain sentence about what becomes public (first name, path, level).
On: the link, Copy and `share/ShareMenu`. Off: asks nothing and says the old link stops working at
once. Before a completed level (`reached_depth` null, 409 `nothing_to_share`) the switch is disabled
with "Finish a level first". Both writes are optimistic (`useProgressShare`) and roll back with the
localized envelope message in a toast.

## API
`GET/PUT/DELETE /api/me/paths/{slug}/share`, `GET /api/progress-cards/{token}`.

## Strings
Namespace `progress-card` (EN and AR, Arabic plural forms for the percent lines). Journeys:
`frontend/e2e/progress-card.spec.ts`.
