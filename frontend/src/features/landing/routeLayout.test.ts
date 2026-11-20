import { describe, expect, it } from "vitest";
import { BOX, routeLayout, trailPath } from "./routeLayout";

const STOP_SIZE = 44;

describe("routeLayout", () => {
  it("is empty for no nodes", () => {
    expect(routeLayout(0)).toEqual([]);
  });

  it.each(Array.from({ length: 12 }, (_, i) => i + 1))("keeps %i nodes inside the box and apart", (count) => {
    const points = routeLayout(count);
    expect(points).toHaveLength(count);
    for (const p of points) {
      expect(p.x).toBeGreaterThanOrEqual(STOP_SIZE / 2);
      expect(p.x).toBeLessThanOrEqual(BOX.width - STOP_SIZE / 2);
      expect(p.y).toBeGreaterThanOrEqual(STOP_SIZE / 2);
      expect(p.y).toBeLessThanOrEqual(BOX.height - STOP_SIZE / 2);
    }
    for (const [i, a] of points.entries()) {
      for (const b of points.slice(i + 1)) {
        expect(Math.hypot(a.x - b.x, a.y - b.y)).toBeGreaterThanOrEqual(STOP_SIZE);
      }
    }
  });

  it("starts top at the inline start and ends at the bottom", () => {
    const points = routeLayout(7);
    const first = points[0];
    const last = points[6];
    expect(first?.y).toBeLessThan(60);
    expect(first?.x).toBeLessThan(BOX.width / 2);
    expect(last?.y).toBeGreaterThan(BOX.height - 60);
    expect(points.map((p) => p.y)).toEqual([...points.map((p) => p.y)].sort((a, b) => a - b));
  });
});

describe("trailPath", () => {
  it("is empty without points and a bare move for one", () => {
    expect(trailPath([])).toBe("");
    expect(trailPath([{ x: 1, y: 2 }])).toBe("M1.0 2.0");
  });

  it("has a cubic segment per gap and ends on the last point", () => {
    const path = trailPath([
      { x: 0, y: 0 },
      { x: 100, y: 50 },
      { x: 0, y: 100 },
    ]);
    expect(path.match(/C/g)).toHaveLength(2);
    expect(path.endsWith("0.0 100.0")).toBe(true);
  });
});
