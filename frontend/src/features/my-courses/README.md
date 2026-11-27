# my-courses (frontend)

The student's course list `/my/courses` (screen S04) inside the student panel (`PanelLayout`, "My courses" active, back to "My dashboard"). A visitor gets the panel guard's sign-in prompt.

- Data: `GET /api/me/courses?status=&limit=10&offset=` (`useMyCourses`, infinite query keyed `["my-courses", status]`); the server decides progress, next lesson and counts.
- Tabs: `CourseTabs` ("In progress (n)", "Completed (n)" from `counts`), roving arrow keys mirrored in RTL; the choice lives in `?tab=in_progress|completed`.
- `CourseRow`: `Thumb` cover, trainer and lesson line, `role="progressbar"` bar named by the course title, "Next: <lesson> (<n> min)" or "Finished on <date>" (viewer zone), "Continue lesson" to `/courses/<slug>?lesson=<position>` or "Review course" to `/courses/<slug>`.
- States: skeleton, error with retry, an empty state per tab, "Load more" while `total` exceeds the shown rows.
- Not here: the live badge on the side menu (`useStudentBadges`, feature `my-live`).
- Strings: namespace `my-courses` (EN and AR). Journeys: `frontend/e2e/my-courses.spec.ts`.
