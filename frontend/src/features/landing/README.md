# landing (frontend)

The public Home page (screen P01) at `/`; it replaces the shell's placeholder home.

- Route: `/` (index route, `SiteLayout` with nothing current and no back bar). Page title is the tagline.
- Endpoints: `GET /api/landing/stats` (`useLandingStats`), `GET /api/paths?limit=100` live items only (`useOpenPaths`, one request shared by the hero faces, the three open-path cards and the three route-picker destinations and the route picker), `GET /api/viewer` through the shell (`useMainAction`).
- Sections: hero (`Hero`, `HeroArt`), numbers strip (`StatsStrip`, counts up once), "Try your route" (`RoutePicker` over the shared `useOpenPaths` query; `useRoutePicker` holds destination, depth and stop, sends and saves nothing; `routeNodes` one node per step plus goal, `routeLayout` snaking positions from the inline start and the Catmull-Rom trail, `RouteMap`, `DestinationPills`, shared `DepthSwitch`; hidden when no path is live), open paths (`OpenPaths`), "the path grows with your contributions" (`CommunitySection`, `useRecentContributions`: `GET /api/contributions/recent?limit=3`, hidden while loading, on error and when empty), FAQ (`Faq`, native `details`), closing call to action and the "Become a trainer" link to `/contact?subject=become_trainer` (`ClosingCta`).
- Rules: main action is sign-up for a visitor and "Open my panel" when signed in; the map action and the paths section are hidden when no path is live; the who-is-here line and the strip are hidden when stats fail; the picture and its three cards are decorative (`aria-hidden`) with generic text; all motion is off under `prefers-reduced-motion` (hiker stands still).
- Strings: namespace `landing` (EN and AR). Deferred sections (courses, live session, trainers) arrive with items 9, 10, 11, 13.
- Journeys: `frontend/e2e/landing.spec.ts`, `frontend/e2e/landing-picker.spec.ts`.
