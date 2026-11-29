import { describe, expect, it } from "vitest";
import { currentStopSlug, positionDots, type PositionStop } from "./positionDots";

const MIDWAY: PositionStop[] = [
  { slug: "html", state: "done" },
  { slug: "js", state: "current" },
  { slug: "git", state: "todo" },
];

describe("positionDots", () => {
  it("keeps the order and the state and ends without a segment", () => {
    expect(positionDots(MIDWAY)).toEqual([
      { slug: "html", state: "done", hasSegment: true },
      { slug: "js", state: "current", hasSegment: true },
      { slug: "git", state: "todo", hasSegment: false },
    ]);
  });

  it("gives no dots for no stops", () => {
    expect(positionDots([])).toEqual([]);
  });
});

describe("currentStopSlug", () => {
  it("is the current stop", () => {
    expect(currentStopSlug(MIDWAY)).toBe("js");
  });

  it("is the last done stop when the route is finished", () => {
    expect(currentStopSlug([{ slug: "a", state: "done" }, { slug: "b", state: "done" }])).toBe("b");
  });

  it("is null when nothing is done and nothing is current", () => {
    expect(currentStopSlug([{ slug: "a", state: "todo" }])).toBeNull();
  });
});
