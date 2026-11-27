# my-live (frontend)

The student's live sessions `/my/live` (screen S05) inside the student panel (`PanelLayout`, "My live sessions" active, back to "My dashboard").

- Data: `GET /api/me/live/registrations` and `/recordings` (`useMyRegistrations`, `useMyRecordings`, infinite queries 10 at a time, key `["my-live", ...]`); `useStudentBadges` reads `GET /api/me/badges` for the side menu (any student page passes it as `badges`).
- `LiveSection`: heading, list, "Load more", skeleton, error with retry and empty state, for both sections.
- `SessionCard`: date chip (amber "Today" or weekday), title (`dir="auto"`), "time · platform · trainer · countdown wording", `JoinAction`, "Add to calendar" (reused from `live`) on later days and "Details" to `/live/<slug>`.
- `JoinAction`: disabled `aria-disabled` "Join · opens 6:20 PM" until `join_opens_at`, then the primary https link (`target=_blank`, `rel="noopener noreferrer"`); when the clock crosses `join_opens_at` and the link is missing it refetches once. The rule is the pure `joinState.ts` (Vitest).
- `RecordingRow`: trainer, minutes, "Part of <path>", "Watch recording" to `/live/<slug>`.
- Strings: namespace `my-live` (EN and AR). Journeys: `frontend/e2e/my-live.spec.ts`.
