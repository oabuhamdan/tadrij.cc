import { describe, expect, it } from "vitest";
import { joinLinkDue, joinStateAt } from "./joinState";

const OPENS = Date.parse("2026-10-20T15:20:00Z");
const ENDS = Date.parse("2026-10-20T16:15:00Z");

describe("joinStateAt", () => {
  it("waits until the join window opens, exactly at the opening instant", () => {
    expect(joinStateAt(OPENS, ENDS, OPENS - 1)).toBe("waiting");
    expect(joinStateAt(OPENS, ENDS, OPENS)).toBe("open");
  });
  it("is over at the end instant", () => {
    expect(joinStateAt(OPENS, ENDS, ENDS - 1)).toBe("open");
    expect(joinStateAt(OPENS, ENDS, ENDS)).toBe("over");
  });
});

describe("joinLinkDue", () => {
  it("asks for a refetch only when the window is open and the link is missing", () => {
    expect(joinLinkDue("open", null)).toBe(true);
    expect(joinLinkDue("open", "https://zoom.example/j/1")).toBe(false);
    expect(joinLinkDue("waiting", null)).toBe(false);
  });
});
