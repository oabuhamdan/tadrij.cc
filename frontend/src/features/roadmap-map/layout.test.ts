import { expect, it } from "vitest";
import { CANVAS_WIDTH, physicalX, positionsOf } from "./layout";
import type { MapNodeData } from "./mapTypes";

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
    available_levels: 1,
    comes_after: after,
  };
}

it("uses the stored coordinates when every node has them", () => {
  const layout = positionsOf([
    node("a", [], 110, 90),
    node("b", ["a"], 310, 90),
  ]);
  expect(layout.positions.get("b")).toEqual({ x: 310, y: 90 });
});

it("computes rows by rank and sides by lane when one node lacks coordinates", () => {
  const layout = positionsOf([
    node("a", [], 1, 1),
    node("b", ["a"], null, null),
    node("c", ["a"], null, null),
    node("d", ["b", "c"], null, null),
  ]);
  const at = (slug: string) => layout.positions.get(slug) ?? { x: NaN, y: NaN };
  const [a, b, c, d] = [at("a"), at("b"), at("c"), at("d")] as const;
  expect(a.y).toBeLessThan(b.y);
  expect(b.y).toBe(c.y);
  expect(b.x).not.toBe(c.x);
  expect(d.y).toBeGreaterThan(b.y);
});

it("survives a cycle without looping", () => {
  expect(
    positionsOf([node("a", ["b"], null, null), node("b", ["a"], null, null)])
      .positions.size,
  ).toBe(2);
});

it("mirrors by direction", () => {
  expect(physicalX(110, "ltr")).toBe(110);
  expect(physicalX(110, "rtl")).toBe(CANVAS_WIDTH - 110);
});
