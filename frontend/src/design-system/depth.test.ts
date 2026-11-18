import { describe, expect, it } from "vitest";
import { depthAfterKey } from "./depth";

describe("depthAfterKey", () => {
  it("moves ArrowRight forward in LTR and backward in RTL (visual next)", () => {
    expect(depthAfterKey("ArrowRight", 0, "ltr")).toBe(1);
    expect(depthAfterKey("ArrowRight", 1, "rtl")).toBe(0);
  });

  it("moves ArrowLeft backward in LTR and forward in RTL", () => {
    expect(depthAfterKey("ArrowLeft", 1, "ltr")).toBe(0);
    expect(depthAfterKey("ArrowLeft", 0, "rtl")).toBe(1);
  });

  it("wraps at both ends, as the ARIA radio pattern does", () => {
    expect(depthAfterKey("ArrowDown", 2, "ltr")).toBe(0);
    expect(depthAfterKey("ArrowUp", 0, "rtl")).toBe(2);
  });

  it("goes to the first and last with Home and End in both directions", () => {
    expect(depthAfterKey("Home", 2, "rtl")).toBe(0);
    expect(depthAfterKey("End", 0, "ltr")).toBe(2);
  });

  it("skips disabled depths and ignores other keys", () => {
    expect(depthAfterKey("ArrowDown", 0, "ltr", [1])).toBe(2);
    expect(depthAfterKey("End", 0, "ltr", [2])).toBe(1);
    expect(depthAfterKey("Enter", 1, "ltr")).toBeNull();
  });
});
