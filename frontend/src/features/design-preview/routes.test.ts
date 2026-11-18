import { afterEach, describe, expect, it, vi } from "vitest";

async function freshRoutes() {
  vi.resetModules();
  return (await import("./routes")).routes;
}

describe("design preview routes", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("are empty when the build flag is off (production)", async () => {
    vi.stubEnv("VITE_DESIGN_PREVIEW", "");
    expect(await freshRoutes()).toEqual([]);
  });

  it("serve the preview, the sample site and panel pages and the crash page when the flag is 1 (dev and e2e)", async () => {
    vi.stubEnv("VITE_DESIGN_PREVIEW", "1");
    expect((await freshRoutes()).map((route) => route.path)).toEqual([
      "design-system",
      "design-system/site/:section",
      "design-system/panel/:panel",
      "design-system/crash",
    ]);
  });
});
