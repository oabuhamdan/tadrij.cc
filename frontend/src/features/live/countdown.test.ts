import { describe, expect, it } from "vitest";
import { countdownAt, inJoinWindow, needsReload } from "./countdown";

const START = Date.parse("2026-10-20T15:30:00Z");
const END = Date.parse("2026-10-20T16:15:00Z");
const before = (ms: number) => START - ms;
const MIN = 60_000;
const HOUR = 60 * MIN;

describe("countdownAt", () => {
  it("shows days when more than 24 hours remain", () => {
    const c = countdownAt(START, END, before(24 * HOUR + 1000));
    expect(c.phase).toBe("days");
    expect(c.parts).toEqual({ days: 1, hours: 0, minutes: 0, seconds: 1 });
  });

  it("shows hours and minutes at exactly 24 hours and below", () => {
    expect(countdownAt(START, END, before(24 * HOUR)).phase).toBe("hours");
    const c = countdownAt(START, END, before(90 * MIN));
    expect(c.phase).toBe("hours");
    expect(c.parts).toEqual({ days: 0, hours: 1, minutes: 30, seconds: 0 });
  });

  it("says starting soon under 10 minutes, not at exactly 10", () => {
    expect(countdownAt(START, END, before(10 * MIN)).phase).toBe("hours");
    expect(countdownAt(START, END, before(10 * MIN - 1000)).phase).toBe("soon");
    expect(countdownAt(START, END, before(1000)).phase).toBe("soon");
  });

  it("is live from the start until the end, then ended", () => {
    expect(countdownAt(START, END, START).phase).toBe("live");
    expect(countdownAt(START, END, END - 1000).phase).toBe("live");
    expect(countdownAt(START, END, END).phase).toBe("ended");
  });
});

describe("inJoinWindow", () => {
  it("opens 10 minutes before the start and closes at the end", () => {
    expect(inJoinWindow(START, END, before(10 * MIN + 1000))).toBe(false);
    expect(inJoinWindow(START, END, before(10 * MIN))).toBe(true);
    expect(inJoinWindow(START, END, END - 1)).toBe(true);
    expect(inJoinWindow(START, END, END)).toBe(false);
  });
});

describe("needsReload", () => {
  const idle = {
    windowOpen: false,
    registered: false,
    canJoin: false,
    ended: false,
    status: "upcoming",
  };

  it("reloads when the window is open and the registered student has no join link yet", () => {
    expect(needsReload({ ...idle, windowOpen: true, registered: true })).toBe(
      true,
    );
    expect(
      needsReload({
        ...idle,
        windowOpen: true,
        registered: true,
        canJoin: true,
      }),
    ).toBe(false);
    expect(needsReload({ ...idle, windowOpen: true })).toBe(false);
  });

  it("reloads once the session ended but the detail is not marked ended", () => {
    expect(needsReload({ ...idle, ended: true })).toBe(true);
    expect(needsReload({ ...idle, ended: true, status: "ended" })).toBe(false);
  });
});
