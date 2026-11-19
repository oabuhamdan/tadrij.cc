/**
 * The text each field shows for a validation reason, the same for the browser's checks and the
 * server's 422 `fields` (spec feature 1). A reason without its own copy falls back to the app's
 * generic `app:fieldErrors.*`.
 */
import { ApiError, fieldErrorKey } from "../../api/ApiError";
import type { FieldReason, SignUpErrors, SignUpField } from "./signUpRules";

const MESSAGE_KEYS: Record<SignUpField, Partial<Record<FieldReason, string>>> = {
  // An all-spaces name is trimmed to empty and answered `too_short` (spec Deviations).
  name: { missing: "auth:errors.nameMissing", too_short: "auth:errors.nameMissing", too_long: "auth:errors.nameTooLong" },
  email: { missing: "auth:errors.emailMissing", too_short: "auth:errors.emailFormat", invalid_format: "auth:errors.emailFormat" },
  password: {
    missing: "auth:errors.passwordMissing",
    too_short: "auth:errors.passwordTooShort",
    too_long: "auth:errors.passwordTooLong",
  },
};

/** The server's body field names for the form's fields. */
const SERVER_FIELDS: Record<string, SignUpField> = { display_name: "name", email: "email", password: "password" };

const REASONS = new Set<string>(["missing", "too_short", "too_long", "invalid_format", "invalid"]);

/** The i18n key of the message for `field` failing with `reason`. */
export function fieldMessageKey(field: SignUpField, reason: FieldReason): string {
  return MESSAGE_KEYS[field][reason] ?? fieldErrorKey(reason);
}

/** The field errors carried by a 422 answer, in the form's own names (`{}` for anything else). */
export function serverFieldErrors(error: unknown): SignUpErrors {
  if (!(error instanceof ApiError) || error.status !== 422) return {};
  const errors: SignUpErrors = {};
  for (const [serverField, reason] of Object.entries(error.fields)) {
    const field = SERVER_FIELDS[serverField];
    if (field && REASONS.has(reason)) errors[field] = reason as FieldReason;
  }
  return errors;
}
