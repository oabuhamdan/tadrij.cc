/**
 * The accessibility sweep's route table: every router path with the role that opens it and one
 * concrete URL from the seed. `src/app/sweepRoutes.test.ts` fails when the router has a path that
 * is neither here nor in `SWEEP_EXCLUSIONS`, so a new page cannot ship unswept.
 */

export type SweepRole = "visitor" | "student" | "owner" | "admin";

export interface SweepRoute {
  /** The router path as the feature declares it, without slashes (`""` is Home, `*` not-found). */
  pattern: string;
  role: SweepRole;
  /** A concrete URL that matches the pattern, using seeded slugs. */
  url: string;
}

/** The seeded demo account each signed-in role uses. */
export const SWEEP_ACCOUNTS: Record<Exclude<SweepRole, "visitor">, string> = {
  student: "nour@tadrij.example",
  owner: "layla@tadrij.example",
  admin: "muna@tadrij.example",
};

export const SWEEP_ROUTES: SweepRoute[] = [
  { pattern: "", role: "visitor", url: "/" },
  { pattern: "sign-up", role: "visitor", url: "/sign-up" },
  { pattern: "sign-in", role: "visitor", url: "/sign-in" },
  { pattern: "contact", role: "visitor", url: "/contact" },
  { pattern: "privacy", role: "visitor", url: "/privacy" },
  { pattern: "terms", role: "visitor", url: "/terms" },
  { pattern: "sponsors", role: "visitor", url: "/sponsors" },
  { pattern: "missing-arabic", role: "visitor", url: "/missing-arabic" },
  { pattern: "verify-email", role: "visitor", url: "/verify-email?token=sweep" },
  { pattern: "forgot-password", role: "visitor", url: "/forgot-password" },
  { pattern: "reset-password", role: "visitor", url: "/reset-password?token=sweep" },
  { pattern: "roadmaps", role: "visitor", url: "/roadmaps" },
  { pattern: "roadmaps/:slug", role: "visitor", url: "/roadmaps/web-development" },
  { pattern: "roadmaps/:slug/contributions", role: "visitor", url: "/roadmaps/web-development/contributions" },
  { pattern: "roadmaps/:slug/:topic", role: "visitor", url: "/roadmaps/web-development/javascript" },
  { pattern: "courses", role: "visitor", url: "/courses" },
  { pattern: "courses/:slug", role: "visitor", url: "/courses/javascript-from-scratch" },
  { pattern: "live", role: "visitor", url: "/live" },
  { pattern: "live/:slug", role: "visitor", url: "/live/html-css-intro" },
  { pattern: "calendar", role: "visitor", url: "/calendar" },
  { pattern: "trainers", role: "visitor", url: "/trainers" },
  { pattern: "trainers/:slug", role: "visitor", url: "/trainers/layla-haddad" },
  { pattern: "invite/:token", role: "visitor", url: "/invite/unknown-token-0123456789abcdef0123" },
  { pattern: "*", role: "visitor", url: "/no-such-page" },
  { pattern: "onboarding", role: "student", url: "/onboarding" },
  { pattern: "dashboard", role: "student", url: "/dashboard" },
  { pattern: "my/roadmap", role: "student", url: "/my/roadmap" },
  { pattern: "my/courses", role: "student", url: "/my/courses" },
  { pattern: "my/live", role: "student", url: "/my/live" },
  { pattern: "my/contributions", role: "student", url: "/my/contributions" },
  { pattern: "owner", role: "owner", url: "/owner" },
  { pattern: "owner/students", role: "owner", url: "/owner/students" },
  { pattern: "owner/editor", role: "owner", url: "/owner/editor" },
  { pattern: "owner/live", role: "owner", url: "/owner/live" },
  { pattern: "owner/contributions", role: "owner", url: "/owner/contributions" },
  { pattern: "admin", role: "admin", url: "/admin" },
  { pattern: "admin/users", role: "admin", url: "/admin/users" },
  { pattern: "admin/paths", role: "admin", url: "/admin/paths" },
  { pattern: "admin/content", role: "admin", url: "/admin/content" },
  { pattern: "admin/sections", role: "admin", url: "/admin/sections" },
  { pattern: "admin/ai-paths", role: "admin", url: "/admin/ai-paths" },
  { pattern: "admin/contributions", role: "admin", url: "/admin/contributions" },
];

/** Router paths deliberately not swept, each with the reason. */
export const SWEEP_EXCLUSIONS: Record<string, string> = {
  "design-system": "design preview, built only with VITE_DESIGN_PREVIEW=1 and never shipped; covered by design-system.spec.ts",
  "design-system/site/:section": "design preview, never shipped; covered by design-system.spec.ts",
  "design-system/panel/:panel": "design preview, never shipped; covered by panel-shell.spec.ts",
  "p/:token": "needs a card a learner turned on (its unavailable state logs a 404); axe runs on the live and the unavailable card in progress-card.spec.ts",
  "design-system/crash": "deliberately throws to show the router error page; covered by shell.spec.ts",
};
