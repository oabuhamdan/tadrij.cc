import { describe, expect, it } from "vitest";
import { relativeDays } from "./relativeDays";

describe("relativeDays", () => {
  it("names today and yesterday", () => {
    expect(relativeDays(0)).toEqual({ kind: "today" });
    expect(relativeDays(1)).toEqual({ kind: "yesterday" });
  });

  it("counts days from two on", () => {
    expect(relativeDays(2)).toEqual({ kind: "days", count: 2 });
    expect(relativeDays(19)).toEqual({ kind: "days", count: 19 });
  });

  it("has no label for a student who never finished a level", () => {
    expect(relativeDays(null)).toEqual({ kind: "never" });
  });
});
