/**
 * Every address the shell links to (spec feature 3, "Site paths module"). The navbar, footer,
 * menus and panel shell use only these, and the feature that serves a page serves exactly this
 * path; until it lands, the link opens the not-found page.
 */
import type { Panel } from "./viewer";

export const HOME_PATH = "/";

/** The six public sections, in navbar order (SiteHeader.dc.html). */
export const PUBLIC_SECTIONS = ["roadmaps", "courses", "live", "calendar", "trainers", "contact", "missing-arabic"] as const;
export type PublicSection = (typeof PUBLIC_SECTIONS)[number];

export const PUBLIC_PATHS: Record<PublicSection, string> = {
  roadmaps: "/roadmaps",
  courses: "/courses",
  live: "/live",
  calendar: "/calendar",
  trainers: "/trainers",
  contact: "/contact",
  "missing-arabic": "/missing-arabic",
};

/** The page that lists resources written only in English (feature `missing-arabic`). */
export const MISSING_ARABIC_PATH = PUBLIC_PATHS["missing-arabic"];

/** The legal pages the footer links to (feature `legal`). */
export const LEGAL_PATHS = { privacy: "/privacy", terms: "/terms" } as const;

/** The project's source code, linked from the footer (opens in a new tab). */
export const GITHUB_URL = "https://github.com/oabuhamdan/tadrij.cc";

/** The page that invites sponsors (feature `sponsors`). */
export const SPONSORS_PATH = "/sponsors";

/** The map of one path, served by item 5 (`roadmap-map`). */
export function roadmapPath(slug: string): string {
  return `${PUBLIC_PATHS.roadmaps}/${slug}`;
}

/** One course page, served by item 9 (`courses`). */
export function coursePath(slug: string): string {
  return `${PUBLIC_PATHS.courses}/${slug}`;
}

/** Served by item 3 (`auth`). */
export const ACCOUNT_PATHS = { signIn: "/sign-in", signUp: "/sign-up" } as const;

/** Where a new account lands after sign-up (design note `n_P12`, S01); served by item 6. */
export const ONBOARDING_PATH = "/onboarding";

/** A route a visitor tried (path slug and depth name), carried through sign-up (note `n_depth`). */
export interface TriedRoute {
  path?: string | null;
  depth?: string | null;
}

/** `base` plus `?path=&depth=` for the parts of `route` that are present. */
function withRoute(base: string, route: TriedRoute): string {
  const params = new URLSearchParams();
  if (route.path) params.set("path", route.path);
  if (route.depth) params.set("depth", route.depth);
  const query = params.toString();
  return query ? `${base}?${query}` : base;
}

/** `/onboarding`, carrying the tried path and depth when given (spec feature 4). */
export function onboardingHref(route: TriedRoute = {}): string {
  return withRoute(ONBOARDING_PATH, route);
}

/** `/sign-up`, carrying the tried path and depth when given (spec feature 4). */
export function signUpHref(route: TriedRoute = {}): string {
  return withRoute(ACCOUNT_PATHS.signUp, route);
}

/** Each panel's side-menu items and their addresses; the first item is the panel's home. */
export const PANEL_PATHS = {
  student: {
    overview: "/dashboard",
    roadmap: "/my/roadmap",
    courses: "/my/courses",
    live: "/my/live",
    contrib: "/my/contributions",
  },
  owner: {
    overview: "/owner",
    students: "/owner/students",
    editor: "/owner/editor",
    live: "/owner/live",
    contrib: "/owner/contributions",
  },
  admin: {
    overview: "/admin",
    users: "/admin/users",
    paths: "/admin/paths",
    content: "/admin/content",
    sections: "/admin/sections",
    aiPaths: "/admin/ai-paths",
    contrib: "/admin/contributions",
  },
} as const satisfies Record<Panel, Record<string, string>>;

/** Where a panel opens (its overview). */
export function panelHomePath(panel: Panel): string {
  return PANEL_PATHS[panel].overview;
}
