import { describe, expect, it } from "vitest";
import { deltaLabel } from "./deltaLabel";

describe("deltaLabel", () => {
  it("writes an absolute gain with a plus and a thousands separator", () => {
    expect(deltaLabel(640, false)).toEqual({ text: "+640", negative: false });
    expect(deltaLabel(1640, false)?.text).toBe("+1,640");
  });

  it("writes a percent gain and a drop, the drop flagged negative", () => {
    expect(deltaLabel(12, true)).toEqual({ text: "+12%", negative: false });
    expect(deltaLabel(-3, true)).toEqual({ text: "-3%", negative: true });
  });

  it("shows no sign at zero and nothing at all for null", () => {
    expect(deltaLabel(0, true)).toEqual({ text: "0%", negative: false });
    expect(deltaLabel(null, true)).toBeNull();
  });
});
