# live (frontend)

Live training: the Live Training page (P06), the session page (P07), the calendar (P08), and the trainer aside (P10).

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

## Calendar (P08)
- Route `/calendar` (`LiveCalendarPage`, `SiteLayout active="calendar"`). Endpoint: `GET /api/live/calendar?from=&to=` through `useCalendar`; state in the URL (`?month=2026-10&day=22`, default today in the display zone).
- `monthGrid.ts` is the pure month maths (Saturday-first cells, request window of the month plus a day each side in UTC, grouping by display-zone day, arrow-key focus moves mirrored in RTL); Vitest in `monthGrid.test.ts`.
- `MonthGrid` is an ARIA grid with one tab stop (roving tabindex): arrows move by day and week, Home and End to the week's ends, Enter or Space picks the day. `DayCell` shows chips (dots under 640 px); chip colour is the path's rank modulo 2, greyed when the session has ended by the app clock. `DayPanel` lists the selected day's sessions. A failed month keeps the grid and shows an alert with retry.
- Strings: `live:calendar.*`. Journeys: `e2e/live.spec.ts` (calendar tests).

## Trainer aside (P10)
- Aside `TrainerLivesAside` mounted on `/trainers/:slug` within `TrainerSections`. Endpoint: `GET /api/live/sessions?when=upcoming&trainer=<slug>&limit=3` through `useTrainerLives`.
- Shows up to 3 upcoming sessions for the trainer, hidden when empty or error. Each session links to `/live/<slug>` with title and date/time/platform meta.
- Strings: `live:trainerAside.*`. Journeys: `e2e/trainers.spec.ts` (trainer profile test includes the aside).
