# courses (frontend)

The public Courses catalogue (screen P04): one card per published course, filtered by roadmap.

- Route: `/courses` (`SiteLayout`, Courses current, back to Home). Endpoints: `GET /api/courses?path=&limit=&offset=` through `useCourseCards` (`useInfiniteQuery`, pages of 12, "Show more courses"), `GET /api/courses/paths` through `useCoursePaths` for the pills.
- Filter (`CourseFilter`): `role="group"` of `aria-pressed` pills, "All courses" first; the choice lives in `?path=<slug>`. An unknown slug shows the empty state; "All courses" stays pressable.
- Card (`CourseCard`): the whole card is one link to `coursePath(slug)`. Cover is the shared `Thumb` drawn from `cover_kind`; the badge is `formatCourseSize` (`courseSize.ts`: lesson count and the sum of lesson minutes, one decimal with `.0` trimmed, Latin digits).
- States: loading skeleton, error with retry, empty, inline error when the next page fails.
- Strings: namespace `courses` (EN and AR). Journeys: `frontend/e2e/courses.spec.ts`.

## Course page (P05, `/courses/:slug`)
- `CoursePage` loads `GET /api/courses/{slug}` through `useCourse`; unknown slug shows a not-found state, a failure an error with retry. Selected lesson is `?lesson=<position>` (`selectedPosition`: invalid means 1), changed with a replace-navigation.
- `CoursePlayer` is a click-to-load facade: no request to the video host before the play button; then one sandboxed, lazy iframe whose `src` is an https URL from the API. A lesson without a valid `video_url` shows "not available yet". Remounted per lesson, so a new lesson starts at the poster.
- `LessonList` (`ol` of buttons, `aria-current`), `PartOfChips` (links to `/roadmaps/<path>?topic=<topic>`), `TrainerLine` (links to `/trainers/<slug>`), `SideCard` (visitor sees "Track this course" linking to `/sign-in?next=<course path>`; signed-in tracking is feature 3).
- Strings: `courses:course.*`. Journeys: `frontend/e2e/course-page.spec.ts`.
