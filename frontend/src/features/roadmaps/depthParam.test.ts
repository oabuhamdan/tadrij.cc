import { describe, expect, it } from "vitest";
import { parseDepth } from "./depthParam";

describe("parseDepth", () => {
  it("accepts the three depths", () => {
    expect(parseDepth("practitioner")).toBe("practitioner");
    expect(parseDepth("mastery")).toBe("mastery");
  });
  it("falls back to essentials for missing or unknown values", () => {
    expect(parseDepth(null)).toBe("essentials");
    expect(parseDepth("expert")).toBe("essentials");
  });
});
