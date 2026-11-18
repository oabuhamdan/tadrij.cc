import { describe, expect, it } from "vitest";
import { countUpValue } from "./countUp";

describe("countUpValue", () => {
  it("starts at 0 and ends exactly at the target", () => {
    expect(countUpValue(4812, 0)).toBe(0);
    expect(countUpValue(4812, 1)).toBe(4812);
  });

  it("eases out: past the halfway value at half the time, and rounds to whole numbers", () => {
    const half = countUpValue(4812, 0.5);
    expect(half).toBeGreaterThan(2406);
    expect(Number.isInteger(half)).toBe(true);
    expect(countUpValue(4812, 0.5)).toBe(Math.round(4812 * (1 - 0.5 ** 3)));
  });

  it("clamps progress outside 0..1", () => {
    expect(countUpValue(10, -1)).toBe(0);
    expect(countUpValue(10, 3)).toBe(10);
  });

  it("keeps a non-integer target exact at the end", () => {
    expect(countUpValue(4.5, 1)).toBe(4.5);
  });
});
