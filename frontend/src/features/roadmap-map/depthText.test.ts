import { expect, it } from "vitest";
import { depthText } from "./depthText";
import type { MapNodeData } from "./mapTypes";

const base = {
  slug: "a",
  title: { ar: "", en: "" },
  short_title: { ar: "", en: "" },
  description: null,
  step: 1,
  step_position: 1,
  map_x: 0,
  map_y: 0,
  from_depth: 1,
  positions: [],
  comes_after: [],
};
const topic = (levels: number): MapNodeData => ({
  ...base,
  kind: "topic",
  available_levels: levels,
});

it("describes the levels of a node", () => {
  expect(depthText(topic(0)).key).toBe("comingSoon");
  expect(depthText(topic(1)).key).toBe("essentialsOnly");
  expect(depthText(topic(3))).toEqual({ key: "levels", count: 3 });
  expect(depthText({ ...topic(0), kind: "fork" }).key).toBe("none");
});
