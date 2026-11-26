import { describe, expect, it } from "vitest";
import { chipOf, hasDefaultNote, parseTab, stampOf, type MyContributionData } from "./statusGroup";

describe("statusGroup", () => {
  it("maps raw statuses to chips", () => {
    expect(chipOf("in_review")).toBe("in_review");
    expect(chipOf("snoozed")).toBe("in_review");
    expect(chipOf("accepted")).toBe("accepted");
    expect(chipOf("changes_requested")).toBe("changes_requested");
    expect(chipOf("declined")).toBe("not_accepted");
    expect(chipOf("duplicate")).toBe("not_accepted");
  });

  it("falls back to All for an unknown tab", () => {
    expect(parseTab("accepted")).toBe("accepted");
    expect(parseTab("declined")).toBe("all");
    expect(parseTab(null)).toBe("all");
  });

  it("uses the default note only for a duplicate without one", () => {
    expect(hasDefaultNote("duplicate", null)).toBe(true);
    expect(hasDefaultNote("duplicate", "Already there")).toBe(false);
    expect(hasDefaultNote("declined", null)).toBe(false);
  });

  it("picks the timestamp the when line uses", () => {
    const row = { status: "in_review", submitted_at: "a", resubmitted_at: null, decided_at: null } as MyContributionData;
    expect(stampOf(row)).toEqual({ verb: "sent", at: "a" });
    expect(stampOf({ ...row, resubmitted_at: "b" })).toEqual({ verb: "resent", at: "b" });
    expect(stampOf({ ...row, status: "accepted", decided_at: "c" })).toEqual({ verb: "accepted", at: "c" });
    expect(stampOf({ ...row, status: "declined", decided_at: "d" })).toEqual({ verb: "reviewed", at: "d" });
  });
});
