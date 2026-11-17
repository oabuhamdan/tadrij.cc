# clock (shared, owned by roadmap items 1 and 2)

The only source of "now" in the frontend (roadmap Decision; ESLint forbids `Date.now()` and `new Date()` outside this folder).

- `ClockProvider` reads `GET /api/time` once (loading state until it answers; on failure the browser clock, silently). With a frozen server clock (`MASAR_NOW`, set by `make e2e`) time does not move.
- `useNow(intervalMs = 1000)`: the current instant as a `Date`, re-rendering every interval (constant when frozen).
- `useToday()`: today's date `YYYY-MM-DD` in the display zone.
- `useTimeZone()`: the viewer's IANA zone, else the platform zone from the API (Amman).
- `formatDate`, `formatTime`, `formatDateTime`, `formatRelative`: `Intl` with Latin digits in Arabic (`ar-u-nu-latn`), as the design writes "22 أكتوبر · 8:00 م". Pass `Intl.DateTimeFormatOptions` overrides as the last argument (`{ hourCycle: "h23" }`).
- `clockSource.ts`: the pure maths (offset, frozen instant, zone choice, calendar date), tested in `clock.test.ts`.

Example: `const now = useNow(); const zone = useTimeZone(); formatDateTime(startsAt, lang, zone)`. Parse API instants with `Date.parse` (allowed anywhere) and compare epoch milliseconds with `now.getTime()`.
