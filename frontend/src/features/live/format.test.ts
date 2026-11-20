import { toDate } from "../../clock/clockSource";
import { describe, expect, it } from "vitest";
import { durationParts, formatRowTime } from "./format";

describe("durationParts", () => {
  it("picks hours, one and a half hours or minutes", () => {
    expect(durationParts(60)).toEqual({ key: "hours", value: 1 });
    expect(durationParts(120)).toEqual({ key: "hours", value: 2 });
    expect(durationParts(90)).toEqual({ key: "hourAndHalf", value: 1.5 });
    expect(durationParts(45)).toEqual({ key: "minutes", value: 45 });
    expect(durationParts(30)).toEqual({ key: "minutes", value: 30 });
    expect(durationParts(58)).toEqual({ key: "minutes", value: 58 });
  });
});

describe("formatRowTime", () => {
  it("formats in the display zone", () => {
    const instant = toDate(Date.parse("2026-10-20T15:30:00Z"));
    expect(formatRowTime(instant, "en", "Asia/Amman")).toBe("Tue 20 · 6:30 PM");
  });
});
