import { describe, expect, it } from "vitest";
import { formatLessonLength, selectedPosition } from "./courseTime";

describe("formatLessonLength", () => {
  it("writes minutes and padded seconds", () => {
    expect(formatLessonLength(500)).toBe("8:20");
    expect(formatLessonLength(65)).toBe("1:05");
  });
  it("adds hours past an hour", () => {
    expect(formatLessonLength(3725)).toBe("1:02:05");
  });
});

describe("selectedPosition", () => {
  it("keeps a valid position", () => {
    expect(selectedPosition("5", 12)).toBe(5);
    expect(selectedPosition("12", 12)).toBe(12);
  });
  it("falls back to the first lesson", () => {
    for (const bad of [null, "", "0", "13", "-1", "abc", "2.5", "1e1"])
      expect(selectedPosition(bad, 12)).toBe(1);
  });
});
