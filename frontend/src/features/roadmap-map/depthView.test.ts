import { describe, expect, it } from "vitest";
import { depthNumber, nodesAtDepth } from "./depthView";
import type { MapNodeData } from "./mapTypes";

function node(
  slug: string,
  comes_after: string[],
  extra: Partial<MapNodeData> = {},
): MapNodeData {
  return {
    slug,
    kind: "topic",
    title: { ar: slug, en: slug },
    short_title: { ar: slug, en: slug },
    description: null,
    step: 1,
    step_position: 1,
    map_x: 100,
    map_y: 100,
    available_levels: 3,
    comes_after,
    from_depth: 1,
    positions: [],
    ...extra,
  };
}

describe("nodesAtDepth", () => {
  const nodes = [
    node("a", []),
    node("b", ["a"], { from_depth: 2 }),
    node("c", ["b"], {
      positions: [{ depth: 3, map_x: 500, map_y: 300 }],
    }),
  ];

  it("drops hidden topics and bypasses them in the trail", () => {
    const shallow = nodesAtDepth(nodes, 1);
    expect(shallow.map((n) => n.slug)).toEqual(["a", "c"]);
    expect(shallow[1]?.comes_after).toEqual(["a"]);
  });

  it("keeps the stored trail once everything appears", () => {
    const deep = nodesAtDepth(nodes, 3);
    expect(deep.map((n) => n.comes_after)).toEqual([[], ["a"], ["b"]]);
  });

  it("uses the depth's position, else the base", () => {
    expect(nodesAtDepth(nodes, 3)[2]).toMatchObject({ map_x: 500, map_y: 300 });
    expect(nodesAtDepth(nodes, 2)[2]).toMatchObject({ map_x: 100, map_y: 100 });
  });

  it("joins predecessors of a hidden node to its successors once", () => {
    const fork = [
      node("a", []),
      node("x", ["a"]),
      node("h", ["a", "x"], { from_depth: 2 }),
      node("z", ["h"]),
    ];
    expect(nodesAtDepth(fork, 1).find((n) => n.slug === "z")?.comes_after).toEqual(["a", "x"]);
  });
});

describe("depthNumber", () => {
  it("numbers the depths 1 to 3", () => {
    expect(depthNumber("mastery")).toBe(3);
  });
});
