# live (frontend)

Live training: the Live Training page (P06) and the session page (P07). Calendar and the trainer aside arrive with the next tickets.

- Route `/live` (`LiveTrainingPage`, `SiteLayout active="live"`, back to Home). Endpoints: `GET /api/live/sessions?when=upcoming|past&path=`, `GET /api/live/paths`, `GET /api/live/sessions/{slug}/calendar.ics?lang=` (through `useLiveSessions`, `useNextSession`, `useLivePaths`).
- Hero (`NextSessionHero`): the soonest session not yet ended, never filtered by the chips. Tabs (`SessionTabs`, `?tab=past`) and path chips (`PathFilter`, `?path=`) filter the timeline through the API.
- Countdown: `countdown.ts` is the pure rule (over 24 h days, under 24 h hours and minutes, under 10 min "Starting soon", then "Live now", then ended); `Countdown` feeds it `useNow()`. Times are shown in the display zone (`useTimeZone`).
- "Add to calendar" (`AddToCalendarButton`) navigates to the `.ics` file and reads "Added" for the rest of the page visit (client state only).
- Path badge colour: the path's rank in the chips modulo 2 (tokens `--color-path-b-*` are the second colour).
- States: loading, error with retry, empty (filtered empty offers "Show all paths").
- Strings: namespace `live` (EN and AR). Journeys: `frontend/e2e/live.spec.ts`; Vitest: `countdown.test.ts`, `format.test.ts`.

## Session page (P07)
- Route `/live/:slug` (`LiveSessionPage` loads, `SessionDetail` lays out; unknown slug shows the shared not-found page). Endpoints: `GET /api/live/sessions/{slug}`, `PUT` and `DELETE /api/live/sessions/{slug}/registration` (`useLiveSession`, `useRegistration`).
- `JoinPanel`: visitor sees "Sign up to join" (`/sign-in?next=/live/<slug>`); a signed-in viewer registers or cancels; a registered one gets the Join link (new tab, `noopener noreferrer`) only when the API returns `join_url` (10 minutes before the start until the end). `useRefetchAtBoundaries` reloads the detail once when the app clock enters the join window or reaches the end.
- `RecordingPlayer`: an embeddable recording loads on a click into a lazy sandboxed iframe (privacy domain only, set by the API); any other recording is a link that opens in a new tab.
- Header chip, countdown boxes and facts all read the app clock and display zone. Strings: `live:session.*`.
