import { describe, expect, it } from "vitest";
import { chooseSlug } from "./chooseSlug";

const OWNED = [{ slug: "web-development" }, { slug: "data-analysis" }];

describe("chooseSlug", () => {
  it("takes the requested owned path", () => {
    expect(chooseSlug(OWNED, "data-analysis", false)).toBe("data-analysis");
  });

  it("falls back to the first owned path when nothing or an unknown path is requested", () => {
    expect(chooseSlug(OWNED, null, false)).toBe("web-development");
    expect(chooseSlug(OWNED, "not-mine", false)).toBe("web-development");
  });

  it("lets an admin who owns nothing open the requested path", () => {
    expect(chooseSlug([], "data-analysis", true)).toBe("data-analysis");
  });

  it("gives an owner of nothing, or an admin with no or a malformed request, no path", () => {
    expect(chooseSlug([], "data-analysis", false)).toBeNull();
    expect(chooseSlug([], null, true)).toBeNull();
    expect(chooseSlug([], "Bad Slug!", true)).toBeNull();
  });
});
