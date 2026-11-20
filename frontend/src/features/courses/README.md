# courses (frontend)

The public Courses catalogue (screen P04): one card per published course, filtered by roadmap.

- Route: `/courses` (`SiteLayout`, Courses current, back to Home). Endpoints: `GET /api/courses?path=&limit=&offset=` through `useCourseCards` (`useInfiniteQuery`, pages of 12, "Show more courses"), `GET /api/courses/paths` through `useCoursePaths` for the pills.
- Filter (`CourseFilter`): `role="group"` of `aria-pressed` pills, "All courses" first; the choice lives in `?path=<slug>`. An unknown slug shows the empty state; "All courses" stays pressable.
- Card (`CourseCard`): the whole card is one link to `coursePath(slug)`. Cover is the shared `Thumb` drawn from `cover_kind`; the badge is `formatCourseSize` (`courseSize.ts`: lesson count and the sum of lesson minutes, one decimal with `.0` trimmed, Latin digits).
- States: loading skeleton, error with retry, empty, inline error when the next page fails.
- Strings: namespace `courses` (EN and AR). Journeys: `frontend/e2e/courses.spec.ts`.
