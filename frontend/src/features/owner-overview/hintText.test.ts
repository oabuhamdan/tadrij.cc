import { describe, expect, it } from "vitest";
import { hintText } from "./hintText";

describe("hintText", () => {
  it("maps each hint code to its strings key", () => {
    expect(hintText({ code: "healthy", depth: null, rate: null }).key).toBe("healthy");
    expect(hintText({ code: "watch", depth: null, rate: null }).key).toBe("watch");
    expect(hintText({ code: "no_data", depth: null, rate: null }).key).toBe("noData");
  });

  it("carries the depth and rate of a weak level", () => {
    expect(hintText({ code: "weak_level", depth: 2, rate: 39 })).toEqual({ key: "weakLevel", values: { depth: 2, rate: 39 } });
  });
});
