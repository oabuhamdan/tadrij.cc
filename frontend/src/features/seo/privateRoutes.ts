/** The panel and account routes that search engines must not index (the same list as robots.txt). */

const PRIVATE_PREFIXES = ["/dashboard", "/my", "/owner", "/admin", "/onboarding", "/sign-in", "/sign-up", "/verify-email", "/forgot-password", "/reset-password", "/invite", "/p"];

/** True for a panel, sign-in, sign-up, onboarding, invite or progress-card address (router path, no `/en`). */
export function isPrivatePath(pathname: string): boolean {
  return PRIVATE_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}
