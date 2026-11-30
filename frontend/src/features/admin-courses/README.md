# admin-courses (frontend)

Admin screen A04 `/admin/content`: courses waiting for approval and the live schedule (roadmap item 20, feature `course-approval`). Backend in `backend/app/admin_courses/`.

- Route `admin/content` (`routes.tsx`, lazy `AdminContentPage`) in the admin `PanelLayout` (`active="content"`, back to `/admin`). Requests wait for the viewer to be an admin, so a visitor or student sees only the shell's guard.
- Tabs (`ContentTabs`): Courses (with "(N waiting)" from the API's `counts.in_review`) and Live sessions, kept in `?tab=lives` (courses is the default and leaves the address clean). Arrow keys move between tabs, mirrored in right-to-left.
- Courses: `GET /api/admin/courses?status=all` (`useAdminCourses`, 20 per page, "Show more"). `CourseRow` shows title, trainer, lesson count, path and topic, a state chip; waiting rows have "Approve and publish" and "Ask for changes" (`ChangesDialog`: required note, counter of 500, the server's message shown in the dialog); published rows link to `/courses/{slug}`; draft rows show the sent-back note.
- Decisions (`useCourseDecision`): `POST /api/admin/courses/{slug}/approve` and `/request-changes`. The answer replaces the cached row and moves the counts (`applyDecision`, Vitest); `admin-overview` is invalidated so the overview's waiting count refreshes. A failure toasts the API message (approve) or shows it in the dialog (ask for changes).
- Live: `GET /api/admin/live?when=all` (`useAdminLive`, fetched only while its tab is open); `LiveRow` shows date (app clock zone), platform, trainer, registrations, the derived state chip and a Details link to `/live/{slug}`.
- States: loading, empty ("No courses waiting") and error with retry in each panel; chips carry words, not colour alone; titles and notes are text (`dir="auto"`).
- Strings: namespace `admin-courses`. Journeys: `frontend/e2e/admin-content.spec.ts` (approve and ask-for-changes answers are intercepted, so the seeded courses stay waiting).
