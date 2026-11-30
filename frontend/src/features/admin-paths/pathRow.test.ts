import { describe, expect, it } from "vitest";
import { actionFor, reviewLabel } from "./pathRow";

describe("actionFor", () => {
  it("assigns an owner when there is none, even if overdue", () => {
    expect(actionFor({ owner: null, review_overdue: true })).toBe("assign");
  });
  it("asks for a review date when the review is late", () => {
    const owner = { slug: "a", name: { ar: "a", en: "a" }, has_account: true };
    expect(actionFor({ owner, review_overdue: true })).toBe("review");
  });
  it("changes the owner otherwise", () => {
    const owner = { slug: "a", name: { ar: "a", en: "a" }, has_account: true };
    expect(actionFor({ owner, review_overdue: false })).toBe("change");
  });
});

describe("reviewLabel", () => {
  it("is empty for a draft never reviewed", () => {
    expect(reviewLabel({ last_reviewed_on: null, review_overdue: false, review_overdue_days: null })).toEqual({ kind: "none" });
  });
  it("says never reviewed for a late path without a date", () => {
    expect(reviewLabel({ last_reviewed_on: null, review_overdue: true, review_overdue_days: null })).toEqual({ kind: "never" });
  });
  it("carries the days late", () => {
    expect(reviewLabel({ last_reviewed_on: "2026-07-03", review_overdue: true, review_overdue_days: 19 })).toEqual({
      kind: "reviewed",
      date: "2026-07-03",
      lateDays: 19,
    });
  });
  it("has no days late on time", () => {
    expect(reviewLabel({ last_reviewed_on: "2026-09-28", review_overdue: false, review_overdue_days: null })).toEqual({
      kind: "reviewed",
      date: "2026-09-28",
      lateDays: null,
    });
  });
});
