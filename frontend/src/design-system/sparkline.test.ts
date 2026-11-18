import { describe, expect, it } from "vitest";
import { sparklinePoints } from "./sparkline";

const BOX = { width: 120, height: 30, pad: 3 };

describe("sparklinePoints", () => {
  it("scales min to the bottom and max to the top across the full width", () => {
    expect(sparklinePoints([0, 10, 5], BOX)).toBe("0,27 60,3 120,15");
  });

  it("draws two points as one line", () => {
    expect(sparklinePoints([2, 4], BOX)).toBe("0,27 120,3");
  });

  it("draws a flat series along the middle", () => {
    expect(sparklinePoints([7, 7, 7], BOX)).toBe("0,15 60,15 120,15");
  });

  it("is empty with fewer than two values", () => {
    expect(sparklinePoints([5], BOX)).toBe("");
    expect(sparklinePoints([], BOX)).toBe("");
  });
});
