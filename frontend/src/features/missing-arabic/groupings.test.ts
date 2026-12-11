import { describe, expect, it } from "vitest";
import { groupByPath, groupByTopic } from "./groupings";
import type { MissingArabicItem } from "./useMissingArabic";

function row(path: string, title: string, topic = "t"): MissingArabicItem {
  return {
    path: { slug: path, title: { ar: path, en: path } },
    topic: { slug: topic, title: { ar: topic, en: topic } },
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

describe("groupByTopic", () => {
  it("keeps the same topic slug of two paths apart and joins a topic split across rows", () => {
    const groups = groupByTopic([row("web", "a", "css"), row("data", "b", "css"), row("web", "c", "css"), row("web", "d", "js")]);
    expect(groups.map((g) => [g.path.slug, g.topic.slug, g.items.length])).toEqual([
      ["web", "css", 2],
      ["data", "css", 1],
      ["web", "js", 1],
    ]);
  });
});
