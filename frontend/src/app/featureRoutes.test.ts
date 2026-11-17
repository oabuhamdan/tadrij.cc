import { describe, expect, it } from "vitest";
import { collectRoutes, discoveredRouteModules, servesIndex } from "./featureRoutes";

describe("feature routes", () => {
  it("discovered from src/features/*/routes.tsx do not collide", () => {
    expect(() => collectRoutes(discoveredRouteModules())).not.toThrow();
  });

  it("refuse a path declared by two features, naming both", () => {
    const modules = {
      "../features/roadmaps/routes.tsx": { routes: [{ path: "roadmaps" }] },
      "../features/catalog/routes.tsx": { routes: [{ path: "/roadmaps/" }] },
    };
    expect(() => collectRoutes(modules)).toThrow(
      'Route "/roadmaps" is declared by both "roadmaps" and "catalog"',
    );
  });

  it("refuse a nested path that repeats another feature's path", () => {
    const modules = {
      "../features/roadmaps/routes.tsx": {
        routes: [{ path: "roadmaps", children: [{ index: true }, { path: ":slug" }] }],
      },
      "../features/maps/routes.tsx": { routes: [{ path: "roadmaps/:slug" }] },
    };
    expect(() => collectRoutes(modules)).toThrow('Route "/roadmaps/:slug"');
  });

  it("keep every route of distinct paths, in module order", () => {
    const modules = {
      "../features/a/routes.tsx": { routes: [{ path: "a" }] },
      "../features/b/routes.tsx": { routes: [{ path: "b" }, { path: "c" }] },
    };
    expect(collectRoutes(modules).map((route) => route.path)).toEqual(["a", "b", "c"]);
  });

  it("serve the index only when a feature declares `/`", () => {
    expect(servesIndex([{ path: "roadmaps" }])).toBe(false);
    expect(servesIndex([{ index: true }])).toBe(true);
    expect(servesIndex([{ path: "/" }])).toBe(true);
    expect(servesIndex([{ children: [{ index: true }] }])).toBe(true);
  });
});
