/**
 * The one error every API call throws: the backend's `{code, message, fields}` envelope plus the
 * HTTP status. Network failures and timeouts use status 0 and codes `network_error` / `timeout`.
 * Show users `t(errorKey(error))`, never `message` (English, for logs and developers).
 */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    /** Field name (dotted, without `body.`) to a validation reason such as `too_long`. */
    readonly fields: Readonly<Record<string, string>> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Envelope codes that have a localized message in `app:errors.*`. */
const KNOWN_CODES = new Set([
  "not_found",
  "method_not_allowed",
  "validation_error",
  "unauthenticated",
  "forbidden",
  "csrf_failed",
  "payload_too_large",
  "rate_limited",
  "service_unavailable",
  "internal_error",
  "network_error",
  "timeout",
]);

/** The i18n key of the message for any thrown value (unknown codes read as `internal_error`). */
export function errorKey(error: unknown): string {
  const code = error instanceof ApiError && KNOWN_CODES.has(error.code) ? error.code : "internal_error";
  return `app:errors.${code}`;
}

/** The i18n key of a validation reason from `ApiError.fields` (`app:fieldErrors.*`). */
export function fieldErrorKey(reason: string): string {
  return `app:fieldErrors.${reason}`;
}

/** Reads the envelope from an error response; a body that is not one becomes `internal_error`. */
export async function apiErrorFrom(response: Response): Promise<ApiError> {
  const fallback = new ApiError(response.status, "internal_error", response.statusText);
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    return fallback;
  }
  if (typeof body !== "object" || body === null) return fallback;
  const { code, message, fields } = body as Record<string, unknown>;
  if (typeof code !== "string") return fallback;
  return new ApiError(
    response.status,
    code,
    typeof message === "string" ? message : "",
    isStringRecord(fields) ? fields : {},
  );
}

function isStringRecord(value: unknown): value is Record<string, string> {
  if (typeof value !== "object" || value === null) return false;
  return Object.values(value).every((item) => typeof item === "string");
}
