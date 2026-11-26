/**
 * Where to go after signing in or up: the `?next` address, only when it is a path inside this
 * app. Anything else (another host, a scheme, a backslash browsers read as a slash, control
 * characters, the auth pages themselves) is refused so `next` cannot send a person off-site or
 * into a loop (spec feature 1, "Pure logic").
 */
export const NEXT_MAX_LENGTH = 512;

const AUTH_PAGES = new Set(["/sign-in", "/sign-up"]);

/** True for C0 controls and DEL, which have no place in an address a person was on. */
function hasControlCharacter(value: string): boolean {
  return [...value].some((char) => {
    const code = char.charCodeAt(0);
    return code < 0x20 || code === 0x7f;
  });
}

/** The pathname part of an in-app path, without a trailing slash (`/sign-up/` → `/sign-up`). */
function pathnameOf(path: string): string {
  const pathname = path.split(/[?#]/, 1)[0] ?? path;
  return pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
}

/** `value` when it is a safe in-app path, else `null`. */
export function safeNext(value: string | null | undefined): string | null {
  if (!value || value.length > NEXT_MAX_LENGTH) return null;
  if (!value.startsWith("/") || value.startsWith("//")) return null;
  if (value.includes("\\") || hasControlCharacter(value)) return null;
  if (AUTH_PAGES.has(pathnameOf(value))) return null;
  return value;
}

/** `path` carrying a safe `next` along (`/sign-in?next=%2Fcourses`), or `path` alone. */
export function withNext(path: string, next: string | null): string {
  const safe = safeNext(next);
  return safe ? `${path}?${new URLSearchParams({ next: safe }).toString()}` : path;
}

const INVITATION_PATH = /^\/invite\/[^/?#]+$/;

/** Where a new account lands after sign-up: a safe `next` only when it is an `/invite/<token>` path, else `null` (onboarding). */
export function signUpArrival(next: string | null | undefined): string | null {
  const safe = safeNext(next);
  return safe && INVITATION_PATH.test(pathnameOf(safe)) ? safe : null;
}
