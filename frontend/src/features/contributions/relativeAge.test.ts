import { describe, expect, it } from "vitest";
import { toDate } from "../../clock/clockSource";
import { relativeAge } from "./relativeAge";

const NOW = toDate(Date.parse("2026-05-10T12:00:00Z"));

describe("relativeAge", () => {
  it("names the largest whole unit", () => {
    expect(relativeAge("2026-05-10T10:00:00Z", NOW, "en")).toBe("2 hours ago");
    expect(relativeAge("2026-05-05T12:00:00Z", NOW, "en")).toBe("5 days ago");
  });

  it("is null under a minute and for a future instant", () => {
    expect(relativeAge("2026-05-10T11:59:30Z", NOW, "en")).toBeNull();
    expect(relativeAge("2026-05-10T12:05:00Z", NOW, "en")).toBeNull();
  });

  it("uses Latin digits in Arabic", () => {
    expect(relativeAge("2026-05-05T12:00:00Z", NOW, "ar")).toMatch(/5/);
  });
});
