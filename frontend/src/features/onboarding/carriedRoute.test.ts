import { describe, expect, it } from "vitest";
import { goalOfPath, parseCarriedRoute } from "./carriedRoute";

const parse = (query: string) => parseCarriedRoute(new URLSearchParams(query));

describe("parseCarriedRoute", () => {
  it("keeps a valid slug and depth", () => {
    expect(parse("path=data-analysis&depth=mastery")).toEqual({ path: "data-analysis", depth: "mastery" });
  });
  it("drops invalid values", () => {
    expect(parse("path=<script>&depth=expert")).toEqual({ path: null, depth: null });
    expect(parse(`path=${"a".repeat(65)}`).path).toBeNull();
    expect(parse(`path=${"a".repeat(64)}`).path).not.toBeNull();
    expect(parse("path=Web_Dev").path).toBeNull();
  });
  it("drops repeated parameters", () => {
    expect(parse("path=a&path=b&depth=mastery&depth=essentials")).toEqual({ path: null, depth: null });
  });
  it("is empty without params", () => {
    expect(parse("")).toEqual({ path: null, depth: null });
  });
});

describe("goalOfPath", () => {
  it("maps the two live paths", () => {
    expect(goalOfPath("web-development")).toBe("web");
    expect(goalOfPath("data-analysis")).toBe("data");
    expect(goalOfPath("other")).toBeNull();
    expect(goalOfPath(null)).toBeNull();
  });
});
