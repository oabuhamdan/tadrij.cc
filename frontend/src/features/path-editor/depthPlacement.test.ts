import { describe, expect, it } from "vitest";
import { clampPoint, hasOverride, placedAt } from "./depthPlacement";
import type { EditorNode } from "./topicRules";

const title = { ar: "", en: "" };
function node(slug: string, parent: string | null, extra: Partial<EditorNode> = {}): EditorNode {
  return {
    slug,
    kind: "topic",
    title,
    comes_after: parent ? [{ slug: parent, title }] : [],
    from_depth: 1,
    levels_available: 3,
    map_x: 100,
    map_y: 100,
    positions: [],
    ...extra,
  };
}

describe("placedAt", () => {
  const nodes = [
    node("a", null),
    node("b", "a", { from_depth: 2 }),
    node("c", "b", { positions: [{ depth: 1, map_x: 300, map_y: 50 }] }),
  ];

  it("shows every topic at its base place on the base layout", () => {
    expect(placedAt(nodes, 0).map((p) => [p.node.slug, p.map_x])).toEqual([
      ["a", 100],
      ["b", 100],
      ["c", 100],
    ]);
  });

  it("hides later topics and applies the depth's place", () => {
    const shallow = placedAt(nodes, 1);
    expect(shallow.map((p) => p.node.slug)).toEqual(["a", "c"]);
    expect(shallow[1]).toMatchObject({ map_x: 300, map_y: 50, comes_after: ["a"] });
  });
});

describe("hasOverride and clampPoint", () => {
  it("knows an override only at its own depth", () => {
    const n = node("c", null, { positions: [{ depth: 2, map_x: 1, map_y: 1 }] });
    expect([hasOverride(n, 0), hasOverride(n, 1), hasOverride(n, 2)]).toEqual([false, false, true]);
  });

  it("keeps a point on the drawing in whole units", () => {
    expect(clampPoint({ x: -5, y: 700.6 })).toEqual({ x: 0, y: 580 });
    expect(clampPoint({ x: 12.4, y: 9.5 })).toEqual({ x: 12, y: 10 });
  });
});
