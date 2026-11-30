import { describe, expect, it } from "vitest";
import { SWEEP_EXCLUSIONS, SWEEP_ROUTES } from "../../e2e/sweepRoutes";
import { claimedPaths, collectRoutes, discoveredRouteModules } from "./featureRoutes";

describe("accessibility sweep route table", () => {
  it("covers every feature route path or excludes it with a reason", () => {
    const covered = new Set([...SWEEP_ROUTES.map((route) => route.pattern), ...Object.keys(SWEEP_EXCLUSIONS)]);
    const featurePaths = claimedPaths(collectRoutes(discoveredRouteModules()));
    const missing = featurePaths.filter((path) => !covered.has(path));
    expect(missing, "router paths missing from e2e/sweepRoutes.ts").toEqual([]);
  });

  it("keeps Home and the not-found page in the table", () => {
    const patterns = SWEEP_ROUTES.map((route) => route.pattern);
    expect(patterns).toContain("");
    expect(patterns).toContain("*");
  });

  it("gives every exclusion a reason", () => {
    for (const reason of Object.values(SWEEP_EXCLUSIONS)) expect(reason.length).toBeGreaterThan(10);
  });
});
