/**
 * Browser-side checks of a suggestion, mirroring the server limits (spec "Security and
 * sanitising": title 3 to 160, reason 5 to 300, https link up to 2048, no control or bidi
 * override characters). The server checks again; these only spare a round trip.
 */
export const TITLE_MIN = 3;
export const TITLE_MAX = 160;
export const REASON_MIN = 5;
export const REASON_MAX = 300;
export const URL_MAX = 2048;

export interface SuggestionValues {
  title: string;
  url: string;
  reason: string;
}

export type SuggestionField = keyof SuggestionValues;
/** Error values are keys of `contributions:form.errors.*`. */
export type SuggestionErrors = Partial<Record<SuggestionField, string>>;

const CONTROL_OR_BIDI = /[\p{Cc}‪-‮⁦-⁩]/u;
const SPACE_OR_CONTROL = /[\s\p{Cc}]/u;

function textError(
  raw: string,
  field: "title" | "reason",
  min: number,
  max: number,
): string | undefined {
  const text = raw.trim().replace(/\s+/gu, " ");
  if (text === "") return `${field}Missing`;
  if (CONTROL_OR_BIDI.test(raw.replace(/[\n\t]/g, " ")))
    return `${field}Invalid`;
  if (text.length < min) return `${field}TooShort`;
  if (raw.trim().length > max) return `${field}TooLong`;
  return undefined;
}

function urlError(raw: string): string | undefined {
  const value = raw.trim();
  if (value === "") return "urlMissing";
  if (value.length > URL_MAX) return "urlTooLong";
  if (SPACE_OR_CONTROL.test(value)) return "urlInvalid";
  try {
    const parsed = new URL(value);
    const ok =
      parsed.protocol === "https:" &&
      parsed.username === "" &&
      parsed.password === "" &&
      parsed.hostname.includes(".");
    return ok ? undefined : "urlInvalid";
  } catch {
    return "urlInvalid";
  }
}

/** The wrong fields of a suggestion as error keys; an empty object means it can be sent. */
export function validateSuggestion(values: SuggestionValues): SuggestionErrors {
  const errors: SuggestionErrors = {};
  const title = textError(values.title, "title", TITLE_MIN, TITLE_MAX);
  const url = urlError(values.url);
  const reason = textError(values.reason, "reason", REASON_MIN, REASON_MAX);
  if (title) errors.title = title;
  if (url) errors.url = url;
  if (reason) errors.reason = reason;
  return errors;
}

/** The error key for a server validation reason (`ApiError.fields`), per field. */
export function errorKeyForReason(
  field: SuggestionField,
  reason: string,
): string | undefined {
  if (field === "url") {
    if (reason === "duplicate") return "urlDuplicate";
    if (reason === "too_long") return "urlTooLong";
    return reason === "missing" ? "urlMissing" : "urlInvalid";
  }
  if (reason === "missing") return `${field}Missing`;
  if (reason === "too_short") return `${field}TooShort`;
  if (reason === "too_long") return `${field}TooLong`;
  return `${field}Invalid`;
}
