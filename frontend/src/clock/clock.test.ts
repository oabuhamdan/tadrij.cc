import { describe, expect, it } from "vitest";
import {
  BROWSER_CLOCK,
  calendarDate,
  clockFromServer,
  DEFAULT_ZONE,
  displayZone,
  instantAt,
} from "./clockSource";
import { formatDate, formatDateTime, formatRelative, formatTime } from "./format";

// The design's sample instant (ADR 0004): 20 Oct 2026, 17:00 in Amman.
const SAMPLE = "2026-10-20T14:00:00Z";
const SAMPLE_MS = Date.parse(SAMPLE);
const AMMAN = "Asia/Amman";
const at = (iso: string) => new Date(iso);
/** Intl uses narrow no-break spaces in some outputs; compare on plain spaces. */
const plain = (text: string) => text.replace(/\s/g, " ");

describe("clock source", () => {
  it("follows a running server clock by the offset measured at receipt", () => {
    const source = clockFromServer({ now: SAMPLE, timezone: AMMAN, frozen: false }, 1_000);
    expect(source.offsetMs).toBe(SAMPLE_MS - 1_000);
    expect(instantAt(source, 1_000)).toBe(SAMPLE_MS);
    expect(instantAt(source, 61_000)).toBe(SAMPLE_MS + 60_000);
  });

  it("stays on the server instant when the server clock is frozen", () => {
    const source = clockFromServer({ now: SAMPLE, timezone: AMMAN, frozen: true }, 1_000);
    expect(instantAt(source, 1_000)).toBe(SAMPLE_MS);
    expect(instantAt(source, 9_999_999)).toBe(SAMPLE_MS);
  });

  it("falls back to the browser clock on an unreadable answer", () => {
    const source = clockFromServer({ now: "not a date", timezone: AMMAN, frozen: true }, 5);
    expect(source).toEqual(BROWSER_CLOCK);
    expect(instantAt(source, 42)).toBe(42);
  });

  it("shows the viewer's zone, else the platform zone, else Amman", () => {
    const source = clockFromServer({ now: SAMPLE, timezone: "Europe/Berlin", frozen: true }, 0);
    expect(displayZone("America/New_York", source)).toBe("America/New_York");
    expect(displayZone(undefined, source)).toBe("Europe/Berlin");
    expect(displayZone(undefined, BROWSER_CLOCK)).toBe(DEFAULT_ZONE);
  });

  it("dates an instant in the display zone, not in UTC", () => {
    // 22:30 UTC on the 20th is already the 21st in Amman (UTC+3).
    expect(calendarDate(Date.parse("2026-10-20T22:30:00Z"), AMMAN)).toBe("2026-10-21");
    expect(calendarDate(SAMPLE_MS, AMMAN)).toBe("2026-10-20");
  });
});

describe("format helpers at the sample instant", () => {
  it("write Arabic with Latin digits, as in the design", () => {
    expect(formatDate(at(SAMPLE), "ar", AMMAN)).toBe("20 أكتوبر");
    expect(plain(formatTime(at(SAMPLE), "ar", AMMAN))).toBe("5:00 م");
    expect(plain(formatDateTime(at("2026-10-22T17:00:00Z"), "ar", AMMAN))).toBe("22 أكتوبر · 8:00 م");
    expect(formatTime(at(SAMPLE), "ar", AMMAN, { hourCycle: "h23" })).toBe("17:00");
  });

  it("write English", () => {
    expect(formatDate(at(SAMPLE), "en", AMMAN)).toBe("October 20");
    expect(plain(formatTime(at(SAMPLE), "en", AMMAN))).toBe("5:00 PM");
    expect(formatTime(at(SAMPLE), "en", AMMAN, { hourCycle: "h23" })).toBe("17:00");
  });

  it("say how far an instant is, in the largest whole unit", () => {
    const now = at(SAMPLE);
    expect(formatRelative(at("2026-10-23T14:00:00Z"), now, "en")).toBe("in 3 days");
    expect(formatRelative(at("2026-10-23T14:00:00Z"), now, "ar")).toBe("خلال 3 أيام");
    expect(formatRelative(at("2026-10-20T15:30:00Z"), now, "en")).toBe("in 1 hour");
    expect(formatRelative(at("2026-10-20T13:55:00Z"), now, "en")).toBe("5 minutes ago");
    expect(formatRelative(at("2026-10-20T14:00:30Z"), now, "en")).toBe("in 30 seconds");
  });
});
