# dashboard (frontend)

The student's dashboard `/dashboard` (screen S02) inside the student panel (`PanelLayout`, "Overview" active, back to Home, crumb "My dashboard"). Sign-in lands here.

- Data: `GET /api/me/dashboard` (`useDashboard`, key `["dashboard"]`, refetched on each visit); the side-menu badge comes from `useStudentBadges` (my-live).
- `GreetingTitle`: `greetingWord(hour)` (morning before 12:00, afternoon before 18:00, else evening; Vitest) from the app clock in the viewer zone, first name, and the next topic, the finished text, or the no-path text.
- `ContinueCard` + `StopStrip`: path and target, selected stop's title and description (selection is local, `aria-pressed`), amber link of the next step (`roadmapLink`): the topic page `/roadmaps/<path>/<topic>?level=`, or `/my/roadmap?path=&topic=` for a fork.
- `MyPathsCard`: rows with depth stripes, started topics, percent, link to `/my/roadmap?path=`; "Add a path" opens `/roadmaps`.
- `NextSessionCard` (empty state links to `/live`) and `GoDeeperCard` (only when the API sends `deeper`).
- Percents count up once through `CountUpPercent` (`useCountUp`, final value under reduced motion).
- `WeeklyGoalCard` (`weekly` of the dashboard): radiogroup 2/4/6 hours with roving arrow keys (`depthAfterKey`), blocks = goal, filled = whole learned hours (`weeklyProgress.ts`), message in a `role="status"` (count-up copy is `aria-hidden`). `useWeeklyGoal` saves with `PUT /api/me/weekly-goal`, optimistic on `["dashboard"]`, rolled back with an error toast on failure.
- States: skeleton, error with retry, empty ("Pick your first path").
- Strings: namespace `dashboard` (EN and AR). Journeys: `frontend/e2e/dashboard.spec.ts`.
