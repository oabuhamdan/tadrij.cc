import { describe, expect, it } from "vitest";
import type { MapNodeData } from "./mapTypes";
import {
  monogram,
  ringSegments,
  startNodeSlug,
  visitorState,
} from "./nodeState";

function node(
  slug: string,
  kind: MapNodeData["kind"],
  after: string[] = [],
): MapNodeData {
  const text = { ar: slug, en: slug };
  return {
    slug,
    kind,
    title: text,
    short_title: text,
    description: null,
    step: 1,
    step_position: 1,
    map_x: 0,
    map_y: 0,
    from_depth: 1,
    positions: [],
    available_levels: 0,
    comes_after: after,
  };
}

describe("visitorState", () => {
  it("opens the first topic only; others are locked", () => {
    expect(visitorState(node("html", "topic"))).toBe("available");
    expect(visitorState(node("js", "topic", ["html"]))).toBe("locked");
  });
  it("gives the fork and the milestone their own signs", () => {
    expect(visitorState(node("fork", "fork", ["git"]))).toBe("fork");
    expect(visitorState(node("end", "milestone", ["git"]))).toBe("milestone");
  });
});

describe("startNodeSlug", () => {
  it("is the first topic that comes after nothing", () => {
    expect(
      startNodeSlug([node("html", "topic"), node("js", "topic", ["html"])]),
    ).toBe("html");
    expect(startNodeSlug([])).toBeNull();
  });
});

describe("ringSegments", () => {
  it("marks as many written segments as levels, never more than three", () => {
    expect(ringSegments(2).map((segment) => segment.written)).toEqual([
      true,
      true,
      false,
    ]);
    expect(ringSegments(0).every((segment) => !segment.written)).toBe(true);
    expect(ringSegments(3).every((segment) => segment.written)).toBe(true);
  });
  it("lays the arcs one after the other", () => {
    const segments = ringSegments(3);
    const first = segments[0] ?? { offset: NaN, length: NaN };
    const second = segments[1] ?? { offset: NaN, length: NaN };
    expect(second.offset).toBeGreaterThan(first.offset + first.length);
  });
});

describe("monogram", () => {
  it("keeps short words, joins inner capitals, else two letters", () => {
    expect(monogram("SQL")).toBe("SQL");
    expect(monogram("HTML")).toBe("HTML");
    expect(monogram("JavaScript")).toBe("JS");
    expect(monogram("Git & GitHub")).toBe("Git");
    expect(monogram("Databases")).toBe("Da");
    expect(monogram("react")).toBe("Re");
  });
});
