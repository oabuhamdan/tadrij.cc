/** Turns a failed schedule or edit request into messages on the right fields (pure, no React). */
import { ApiError, errorKey, fieldErrorKey } from "../../api/ApiError";
import type { FormField } from "./scheduleForm";

export interface SubmitErrors {
  /** i18n keys of the message under each field. */
  fields: Partial<Record<FormField, string>>;
  /** i18n key of a message that belongs to no field (shown as an alert above the button). */
  general: string | null;
}

/** API field name to the form's field. */
const FIELD_OF: Record<string, FormField> = {
  title: "title",
  topic: "option",
  level: "option",
  date: "date",
  time: "time",
  duration_minutes: "duration",
  join_url: "joinUrl",
};

/** Codes whose message sits on a field, and which one (the API says it too; this is the fallback). */
const CODE_FIELD: Record<string, FormField> = {
  starts_in_past: "date",
  join_url_host_mismatch: "joinUrl",
  invalid_url: "joinUrl",
  level_not_available: "option",
  topic_not_found: "option",
  level_needs_topic: "option",
};

const CODE_ONLY = new Set([
  "session_ended",
  "path_has_no_owner",
  "session_not_found",
]);
const REASONS = new Set([
  "missing",
  "too_short",
  "too_long",
  "out_of_range",
  "invalid_choice",
  "invalid_format",
  "invalid_url",
  "invalid",
]);

const codeKey = (code: string) => `owner-live:errors.${code}`;

/** Never shows a raw code: unknown ones read as the generic server error. */
export function submitErrors(error: unknown): SubmitErrors {
  if (!(error instanceof ApiError))
    return { fields: {}, general: errorKey(error) };
  if (CODE_ONLY.has(error.code))
    return { fields: {}, general: codeKey(error.code) };
  const codeField = CODE_FIELD[error.code];
  if (codeField)
    return { fields: { [codeField]: codeKey(error.code) }, general: null };
  if (error.code === "validation_error") {
    const fields: SubmitErrors["fields"] = {};
    for (const [name, reason] of Object.entries(error.fields)) {
      const field = FIELD_OF[name];
      if (field)
        fields[field] = fieldErrorKey(REASONS.has(reason) ? reason : "invalid");
    }
    return Object.keys(fields).length > 0
      ? { fields, general: null }
      : { fields: {}, general: errorKey(error) };
  }
  return { fields: {}, general: errorKey(error) };
}
