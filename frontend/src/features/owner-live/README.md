# owner-live (frontend)

The path owner's live sessions page (O05, roadmap item 16, features `schedule` and `recording`). Backend in `backend/app/owner_live/`; the guard, path list and picker come from `features/owner-panel/` (`OwnerPanelPage`).

## Route

`/owner/live` (`routes.tsx`, lazy `OwnerLivePage`) inside `OwnerPanelPage` (active `live`, back to the overview, crumb "My live sessions"). `?path=<slug>` chooses the path; the page is keyed by it so the form and list reset on a switch.

## Data (`useOwnerLive.ts`, key `["owner-live", slug, ...]`)

- `GET /api/owner/paths/{slug}/live/sessions` (infinite query, 50 at a time, "Show more") and `/live/options` (topics with their written levels).
- `PUT` / `DELETE .../sessions/{session}/recording` (`useSetRecording`, `useClearRecording`), same refresh.
- `POST` schedule, `PATCH` edit, `DELETE` cancel; each refetches the list and invalidates the `live` and `my-live` keys.

## Parts

- `ScheduleCard` (in `OwnerLivePage`): `ScheduleForm` plus a polite status "Session scheduled and added to the calendar"; the form remounts empty after success. An admin on a path with no owner profile (409 `path_has_no_owner`) gets an alert instead of the form.
- `ScheduleForm`: title, topic and level (one select: path-wide, whole topic, or topic and level), date, time in Amman, duration, platform radios, meeting link (`dir="ltr"`). Empty required fields show "required" without a request; server errors land on their field with `aria-invalid` (`submitErrors.ts`, Vitest), never as a raw code.
- `scheduleForm.ts`: form values to the API's bodies; an edit sends only the changed fields so an unchanged start is not re-checked against "now".
- `SessionRow`: title (`dir="auto"`), "weekday · time · platform · registrations", chip (Upcoming, Live now, No recording, Recorded) and "Edit" while the session has not ended; an ended session offers no edit or cancel but "Add recording" (primary, chip "No recording") or "Replace recording" (chip "Recorded").
- `RecordingDialog`: one https link field (YouTube or Vimeo hint, `dir=ltr`), prefilled when a recording exists; `invalid_url` and `session_not_ended` land on the field (`recordingErrors.ts`, Vitest); success toast; "Remove recording" asks for a confirm inside the dialog. The link is only ever an input value, never embedded here.
- `EditSessionDialog` (form prefilled, "Cancel session" button) and `CancelSessionDialog` (confirm; "Keep the session" returns to the edit dialog). Both use the shared `Modal` (focus trap, Escape).
- List states: loading, error with retry, empty.

Strings: namespace `owner-live` (EN and AR). Journeys: `frontend/e2e/owner-live.spec.ts` (every session a journey creates is removed in `afterEach`; sessions are dated 2027-02-10 so the seeded lists stay as other specs expect).

Recording journey: it replaces the seeded recording of `html-css-intro` and puts it back in `afterEach`; removal is answered by a route stub so `/live` and `my-live` specs keep their seeded recordings.
