import { describe, expect, it } from "vitest";
import { groupByPath } from "./groupByPath";
import type { MissingArabicItem } from "./useMissingArabic";

function row(path: string, title: string): MissingArabicItem {
  return {
    path: { slug: path, title: { ar: path, en: path } },
    topic: { slug: "t", title: { ar: "t", en: "t" } },
    depth: "essentials",
    resource: { kind: "video", title: { ar: title, en: title }, url: "https://example.com" },
  };
}

describe("groupByPath", () => {
  it("groups rows by path and keeps their order", () => {
    const groups = groupByPath([row("web", "a"), row("web", "b"), row("data", "c")]);
    expect(groups.map((g) => [g.path.slug, g.items.length])).toEqual([["web", 2], ["data", 1]]);
  });

  it("joins a path that continues on a later page", () => {
    const groups = groupByPath([row("web", "a"), row("data", "b"), row("web", "c")]);
    expect(groups.map((g) => g.items.map((i) => i.resource.title.en))).toEqual([["a", "c"], ["b"]]);
  });

  it("is empty for no rows", () => {
    expect(groupByPath([])).toEqual([]);
  });
});
