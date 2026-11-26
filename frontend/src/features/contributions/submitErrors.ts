/** Reads a failed send or resend: which fields the server named, or which alert to show. */
import { ApiError } from "../../api/ApiError";
import {
  errorKeyForReason,
  type SuggestionErrors,
  type SuggestionField,
} from "./suggestionRules";

const FIELDS: readonly SuggestionField[] = ["title", "url", "reason"];

/** The field errors a 422 or the 409 duplicate names; `null` when none belongs to a field. */
export function serverFieldErrors(error: unknown): SuggestionErrors | null {
  if (
    !(error instanceof ApiError) ||
    (error.status !== 422 && error.status !== 409)
  )
    return null;
  const errors: SuggestionErrors = {};
  for (const field of FIELDS) {
    const reason = error.fields[field];
    const key = reason ? errorKeyForReason(field, reason) : undefined;
    if (key) errors[field] = key;
  }
  return Object.keys(errors).length > 0 ? errors : null;
}

/** The alert a failure without a field shows: too many open, waiting, no longer editable, or a generic failure. */
export function failureKey(error: unknown): "tooManyOpen" | "rateLimited" | "notEditable" | "generic" {
  if (error instanceof ApiError && error.code === "not_editable")
    return "notEditable";
  if (error instanceof ApiError && error.code === "too_many_open")
    return "tooManyOpen";
  if (error instanceof ApiError && error.status === 429) return "rateLimited";
  return "generic";
}
