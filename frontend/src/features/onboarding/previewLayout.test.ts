import { describe, expect, it } from "vitest";
import type { MapNodeData } from "../roadmap-map/mapTypes";
import {
  PREVIEW_HEIGHT,
  PREVIEW_MARGIN,
  PREVIEW_WIDTH,
  previewLayout,
} from "./previewLayout";

function node(
  slug: string,
  after: string[],
  x: number | null,
  y: number | null,
): MapNodeData {
  const text = { ar: slug, en: slug };
  return {
    slug,
    kind: "topic",
    title: text,
    short_title: text,
    description: null,
    step: 1,
    step_position: 1,
    map_x: x,
    map_y: y,
    from_depth: 1,
    positions: [],
    comes_after: after,
    available_levels: 3,
  };
}

const NODES = [
  node("a", [], 100, 80),
  node("b", ["a"], 450, 290),
  node("c", ["b"], 800, 500),
];

describe("previewLayout", () => {
  it("keeps every node inside the box with the margin", () => {
    const points = [...previewLayout(NODES, "ltr").values()];
    for (const { x, y } of points) {
      expect(x).toBeGreaterThanOrEqual(PREVIEW_MARGIN - 0.001);
      expect(x).toBeLessThanOrEqual(PREVIEW_WIDTH - PREVIEW_MARGIN + 0.001);
      expect(y).toBeGreaterThanOrEqual(PREVIEW_MARGIN - 0.001);
      expect(y).toBeLessThanOrEqual(PREVIEW_HEIGHT - PREVIEW_MARGIN + 0.001);
    }
  });

  it("mirrors across the box in a right-to-left page", () => {
    const ltr = previewLayout(NODES, "ltr");
    const rtl = previewLayout(NODES, "rtl");
    expect(rtl.get("a")?.x).toBeCloseTo(PREVIEW_WIDTH - (ltr.get("a")?.x ?? 0));
    expect(rtl.get("a")?.y).toBeCloseTo(ltr.get("a")?.y ?? -1);
  });

  it("still draws every node when coordinates are missing", () => {
    const layout = previewLayout(
      NODES.map((n) => ({ ...n, map_x: null, map_y: null })),
      "ltr",
    );
    expect(layout.size).toBe(3);
  });

  it("centres a single node and draws nothing for none", () => {
    const one = previewLayout([node("a", [], 10, 10)], "ltr").get("a");
    expect(one).toEqual({ x: PREVIEW_WIDTH / 2, y: PREVIEW_HEIGHT / 2 });
    expect(previewLayout([], "ltr").size).toBe(0);
  });
});
