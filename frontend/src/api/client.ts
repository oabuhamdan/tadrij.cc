/**
 * The only HTTP caller in the app (ESLint forbids `fetch` elsewhere).
 *
 * `api` is an `openapi-fetch` client typed by the generated `schema.ts` (same-origin `/api`).
 * Every request gets a 15 s timeout; POST, PUT, PATCH and DELETE carry the CSRF token from the
 * `tadrij_csrf` cookie (fetched from `GET /api/csrf` when missing, refreshed and retried once on
 * `csrf_failed`). Any non-2xx answer, network failure or timeout is thrown as `ApiError`, so a
 * call either resolves with data or rejects; wrap it in `ok()` to get the data typed.
 */
import createClient from "openapi-fetch";
import { ApiError, apiErrorFrom } from "./ApiError";
import type { paths } from "./schema";

export const TIMEOUT_MS = 15_000;
const CSRF_COOKIE = "tadrij_csrf";
const CSRF_HEADER = "X-CSRF-Token";
const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

/** The CSRF token the API set in the cookie, if any. */
function csrfFromCookie(): string | null {
  for (const part of document.cookie.split(";")) {
    const [name, ...value] = part.trim().split("=");
    if (name === CSRF_COOKIE) return decodeURIComponent(value.join("="));
  }
  return null;
}

/** `fetch` with the timeout, turning failures into `ApiError` (status 0). */
async function send(request: Request): Promise<Response> {
  const signal = AbortSignal.any([request.signal, AbortSignal.timeout(TIMEOUT_MS)]);
  try {
    return await fetch(new Request(request, { signal, credentials: "same-origin" }));
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new ApiError(0, "timeout", "The request timed out.");
    }
    throw new ApiError(0, "network_error", "The server could not be reached.");
  }
}

/** A token from the cookie, or a fresh one from the API (which also sets the cookie). */
async function csrfToken(refresh: boolean): Promise<string> {
  const stored = refresh ? null : csrfFromCookie();
  if (stored) return stored;
  const response = await send(new Request(new URL("/api/csrf", window.location.origin)));
  if (!response.ok) throw await apiErrorFrom(response);
  const body = (await response.json()) as { token: string };
  return body.token;
}

/** Sends a state-changing request with the CSRF header, retrying once with a fresh token. */
async function sendWithCsrf(request: Request): Promise<Response> {
  const retry = request.clone();
  const first = new Request(request);
  first.headers.set(CSRF_HEADER, await csrfToken(false));
  const response = await send(first);
  if (response.status !== 403) return response;
  const error = await apiErrorFrom(response.clone());
  if (error.code !== "csrf_failed") return response;
  retry.headers.set(CSRF_HEADER, await csrfToken(true));
  return send(retry);
}

/** The `fetch` given to openapi-fetch: CSRF, timeout, and `ApiError` for every failure. */
async function tadrijFetch(request: Request): Promise<Response> {
  const response = UNSAFE_METHODS.has(request.method)
    ? await sendWithCsrf(request)
    : await send(request);
  if (!response.ok) throw await apiErrorFrom(response);
  return response;
}

/** The typed API client: `api.GET("/api/time")`, `api.POST("/api/…", { body })`. */
export const api = createClient<paths>({ baseUrl: window.location.origin, fetch: tadrijFetch });

/**
 * The data of a call that succeeded. Failures already threw `ApiError`, so the only case left
 * is a response without a body (204), which resolves to `undefined` as its type says.
 */
export async function ok<T>(call: Promise<{ data?: T }>): Promise<T> {
  const { data } = await call;
  return data as T;
}
