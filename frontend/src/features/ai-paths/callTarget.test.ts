import { describe, expect, it } from "vitest";
import { parseTarget } from "./callTarget";

describe("parseTarget", () => {
  it("splits a topic, level and resource target", () => {
    expect(parseTarget("topic:intro/level:2/resource:7")).toEqual([
      { kind: "topic", value: "intro" },
      { kind: "level", value: "2" },
      { kind: "resource", value: "7" },
    ]);
  });

  it("keeps field names and unknown shapes as raw text", () => {
    expect(parseTarget("title,summary")).toEqual([
      { kind: "raw", value: "title,summary" },
    ]);
    expect(parseTarget("topic:a/other:1")).toEqual([
      { kind: "raw", value: "topic:a/other:1" },
    ]);
    expect(parseTarget("topic:")).toEqual([{ kind: "raw", value: "topic:" }]);
  });
});
