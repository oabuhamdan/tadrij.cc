/**
 * Feature routes, discovered from `src/features/<feature>/routes.tsx` (each exports
 * `routes: RouteObject[]`, paths relative to `/`), so a feature never edits a shell file.
 * Two features claiming the same path is a startup error, caught by a Vitest test too.
 */
import type { RouteObject } from "react-router";

export interface RoutesModule {
  routes: RouteObject[];
}

/** `roadmaps/:slug` for `/roadmaps/:slug/`; the index route of `/` is "". */
function normalize(path: string): string {
  return path.replace(/^\/+|\/+$/g, "");
}

/** Every full path a route tree claims (index routes claim their parent's path). */
export function claimedPaths(routes: RouteObject[], parent = ""): string[] {
  return routes.flatMap((route) => {
    const own = route.index ? parent : [parent, normalize(route.path ?? "")].filter(Boolean).join("/");
    const children = route.children ? claimedPaths(route.children, own) : [];
    // A pathless layout route claims nothing itself, only its children do.
    const claims = route.index || route.path !== undefined ? [own] : [];
    return [...claims, ...children];
  });
}

/** The routes of every feature module, refusing a path two features claim (names both). */
export function collectRoutes(modules: Record<string, RoutesModule>): RouteObject[] {
  const owners = new Map<string, string>();
  for (const [file, module] of Object.entries(modules)) {
    const feature = /features\/([^/]+)\//.exec(file)?.[1] ?? file;
    for (const path of new Set(claimedPaths(module.routes))) {
      const owner = owners.get(path);
      if (owner !== undefined) {
        throw new Error(`Route "/${path}" is declared by both "${owner}" and "${feature}"`);
      }
      owners.set(path, feature);
    }
  }
  return Object.values(modules).flatMap((module) => module.routes);
}

/** True when some feature already serves `/` (then the placeholder home is not mounted). */
export function servesIndex(routes: RouteObject[]): boolean {
  return claimedPaths(routes).includes("");
}

/** The feature route modules found at build time. */
export function discoveredRouteModules(): Record<string, RoutesModule> {
  return import.meta.glob<RoutesModule>("../features/*/routes.tsx", { eager: true });
}
