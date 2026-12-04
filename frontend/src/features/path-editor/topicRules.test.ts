import { describe, expect, it } from "vitest";
import {
  canBeFirst,
  newParentOptions,
  parentOptions,
  validateTitle,
  type EditorNode,
} from "./topicRules";

const node = (
  slug: string,
  after: string | null,
  kind: EditorNode["kind"] = "topic",
): EditorNode => ({
  slug,
  kind,
  title: { ar: slug, en: slug },
  comes_after: after ? [{ slug: after, title: { ar: after, en: after } }] : [],
  levels_available: 0,
  map_x: null,
  map_y: null,
  from_depth: 1,
  positions: [],
});

const nodes = [
  node("a", null),
  node("b", "a"),
  node("fork", "b", "fork"),
  node("c", "fork"),
  node("d", "c"),
];

const slugs = (list: EditorNode[]) => list.map((item) => item.slug);

describe("parentOptions", () => {
  it("leaves out the node and everything that comes after it", () => {
    const target = nodes[1] as EditorNode;
    expect(slugs(parentOptions(nodes, target))).toEqual(["a"]);
  });

  it("offers a fork only topics outside its own branch", () => {
    const fork = nodes[2] as EditorNode;
    expect(slugs(parentOptions(nodes, fork))).toEqual(["a", "b"]);
  });

  it("offers a new fork or milestone only topics, a new topic every node", () => {
    expect(slugs(newParentOptions(nodes, "milestone"))).not.toContain("fork");
    expect(slugs(newParentOptions(nodes, "topic"))).toContain("fork");
  });
});

describe("canBeFirst", () => {
  it("is true for the only first topic and false for a fork or when another is first", () => {
    expect(canBeFirst(nodes, nodes[0] as EditorNode)).toBe(true);
    expect(canBeFirst(nodes, nodes[1] as EditorNode)).toBe(false);
    expect(canBeFirst(nodes, nodes[2] as EditorNode)).toBe(false);
  });
});

describe("validateTitle", () => {
  it("needs 1 to 120 characters in each language", () => {
    expect(validateTitle({ ar: "س", en: "a".repeat(120) })).toEqual({});
    expect(validateTitle({ ar: " ", en: "a".repeat(121) })).toEqual({
      ar: "required",
      en: "too_long",
    });
  });
});
