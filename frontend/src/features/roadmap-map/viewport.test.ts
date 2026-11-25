import { describe, expect, it } from "vitest";
import {
  KEEP_VISIBLE,
  MAX_SCALE,
  MIN_SCALE,
  centerOn,
  clampPan,
  coverView,
  fit,
  fitWidth,
  panIntoView,
  zoomAround,
} from "./viewport";

const content = { width: 900, height: 580 };
const view = { width: 600, height: 400 };

describe("zoomAround", () => {
  it("keeps the drawing point under the cursor where it is", () => {
    const start = { scale: 1, x: -40, y: -10 };
    const cursor = { x: 300, y: 120 };
    const before = {
      x: (cursor.x - start.x) / start.scale,
      y: (cursor.y - start.y) / start.scale,
    };
    const next = zoomAround(start, 1.25, cursor);
    expect(next.scale).toBeCloseTo(1.25);
    expect((cursor.x - next.x) / next.scale).toBeCloseTo(before.x);
    expect((cursor.y - next.y) / next.scale).toBeCloseTo(before.y);
  });

  it("stops at 0.6 and 1.6", () => {
    const origin = { x: 0, y: 0 };
    expect(zoomAround({ scale: 1, x: 0, y: 0 }, 10, origin).scale).toBe(
      MAX_SCALE,
    );
    expect(zoomAround({ scale: 1, x: 0, y: 0 }, 0.01, origin).scale).toBe(
      MIN_SCALE,
    );
  });

  it("does not move the drawing once the limit is reached", () => {
    const atLimit = { scale: MAX_SCALE, x: -20, y: -30 };
    expect(zoomAround(atLimit, 2, { x: 100, y: 100 })).toEqual(atLimit);
  });
});

describe("fit and centre", () => {
  it("fits the whole drawing, centred", () => {
    const result = fit(content, view);
    expect(result.scale).toBeCloseTo(600 / 900);
    expect(result.scale * content.width + 2 * result.x).toBeCloseTo(view.width);
    expect(result.x).toBeCloseTo(0);
    expect(result.scale * content.height + 2 * result.y).toBeCloseTo(
      view.height,
    );
  });

  it("never fits smaller than the minimum scale", () => {
    expect(fit({ width: 5000, height: 5000 }, view).scale).toBe(MIN_SCALE);
  });

  it("fits the width from the top for a phone", () => {
    const result = fitWidth(
      { width: 400, height: 900 },
      { width: 390, height: 600 },
    );
    expect(result.scale).toBeCloseTo(390 / 400);
    expect(result.y).toBe(0);
  });

  it("puts a drawing point in the middle of the box", () => {
    const result = centerOn({ x: 100, y: 90 }, view, 1);
    expect(100 * result.scale + result.x).toBe(300);
    expect(90 * result.scale + result.y).toBe(200);
  });

  it("settles a start near the edge against the edge instead of leaving an empty strip", () => {
    const centred = centerOn({ x: 100, y: 90 }, view, 1);
    const settled = coverView(centred, content, view);
    expect(settled.x).toBe(0);
    expect(settled.y).toBe(0);
  });
});

describe("clampPan", () => {
  it("keeps part of the drawing in the box", () => {
    const far = clampPan({ scale: 1, x: -5000, y: 5000 }, content, view);
    expect(far.x).toBe(KEEP_VISIBLE - content.width);
    expect(far.y).toBe(view.height - KEEP_VISIBLE);
  });

  it("leaves a position that keeps the drawing visible alone", () => {
    const state = { scale: 1, x: -100, y: 20 };
    expect(clampPan(state, content, view)).toEqual(state);
  });
});

describe("panIntoView", () => {
  const target = { x: 700, y: 100, width: 140, height: 100 };

  it("moves just enough to show a node outside the box", () => {
    const next = panIntoView({ scale: 1, x: 0, y: 0 }, target, view, 20);
    expect(target.x + target.width + next.x).toBe(view.width - 20);
    expect(next.y).toBe(0);
  });

  it("does nothing for a node already visible", () => {
    const state = { scale: 1, x: -300, y: 0 };
    expect(panIntoView(state, target, view)).toEqual(state);
  });
});
