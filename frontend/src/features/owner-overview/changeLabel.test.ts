import { describe, expect, it } from "vitest";
import { changeLabel } from "./changeLabel";

describe("changeLabel", () => {
  it("writes a count with its sign", () => {
    expect(changeLabel(2, "count", "pts")).toEqual({ text: "+2", negative: false });
    expect(changeLabel(0, "count", "pts")).toEqual({ text: "0", negative: false });
  });

  it("writes a share as a plain percent", () => {
    expect(changeLabel(50, "share", "pts")).toEqual({ text: "50%", negative: false });
  });

  it("writes points with the translated word and marks a drop", () => {
    expect(changeLabel(3, "points", "pts")?.text).toBe("+3 pts");
    expect(changeLabel(-4, "points", "نقاط")).toEqual({ text: "-4 نقاط", negative: true });
  });

  it("writes a percent change with a sign and groups thousands", () => {
    expect(changeLabel(1200, "percent", "pts")?.text).toBe("+1,200%");
    expect(changeLabel(-3, "percent", "pts")).toEqual({ text: "-3%", negative: true });
  });

  it("shows nothing when there is nothing to compare with", () => {
    expect(changeLabel(null, "percent", "pts")).toBeNull();
  });
});
