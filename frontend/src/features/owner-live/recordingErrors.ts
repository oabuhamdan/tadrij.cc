/** Turns a failed recording request into the i18n key of the message shown on the link field (pure, no React). */
import { ApiError, errorKey } from "../../api/ApiError";

/** `invalid_url` (not https, not YouTube or Vimeo) and `session_not_ended` sit on the field; the rest read as the generic error. */
export function recordingErrorKey(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "invalid_url" || error.fields.recording_url)
      return "owner-live:recording.errors.invalid_url";
    if (error.code === "session_not_ended")
      return "owner-live:recording.errors.session_not_ended";
    if (error.code === "session_not_found")
      return "owner-live:errors.session_not_found";
  }
  return errorKey(error);
}
