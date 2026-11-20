import { expect, it } from "vitest";
import { edgePath } from "./edges";

it("runs straight sideways between nodes on one row, leaving at the node edge", () => {
  expect(edgePath({ x: 100, y: 90 }, { x: 300, y: 90 })).toBe(
    "M146 90 C200 90 200 90 254 90",
  );
});

it("is the mirror image when the points are mirrored", () => {
  expect(edgePath({ x: 800, y: 90 }, { x: 600, y: 90 })).toBe(
    "M754 90 C700 90 700 90 646 90",
  );
});

it("leaves downwards for nodes stacked more than they are apart", () => {
  expect(edgePath({ x: 100, y: 90 }, { x: 120, y: 300 })).toBe(
    "M100 136 C100 195 120 195 120 254",
  );
});

it("draws nothing between the same point", () => {
  expect(edgePath({ x: 1, y: 1 }, { x: 1, y: 1 })).toBe("");
});
