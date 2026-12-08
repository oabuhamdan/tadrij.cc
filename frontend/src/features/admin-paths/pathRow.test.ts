import { describe, expect, it } from "vitest";
import { checklistKind, needsReviewDate, ownerActionFor, reviewLabel } from "./pathRow";

const owner = { slug: "a", name: { ar: "a", en: "a" }, has_account: true };
const goLive = { ready: true, missing: [] as ("owner" | "audience" | "hours")[], advice: [] as ("no_topics" | "owner_hidden" | "not_reviewed")[] };

describe("ownerActionFor", () => {
  it("assigns when there is no owner and changes otherwise", () => {
    expect(ownerActionFor({ owner: null })).toBe("assign");
    expect(ownerActionFor({ owner })).toBe("change");
  });
});

describe("needsReviewDate", () => {
  it("is true when overdue or never reviewed, false when on time", () => {
    expect(needsReviewDate({ last_reviewed_on: "2026-07-03", review_overdue: true })).toBe(true);
    expect(needsReviewDate({ last_reviewed_on: null, review_overdue: false })).toBe(true);
    expect(needsReviewDate({ last_reviewed_on: "2026-09-28", review_overdue: false })).toBe(false);
  });
});

describe("checklistKind", () => {
  it("hides for live, asks for a draft that lacks things, and is ready otherwise", () => {
    expect(checklistKind({ status: "live", go_live: goLive })).toBe("hidden");
    expect(checklistKind({ status: "draft", go_live: { ...goLive, ready: false, missing: ["owner"] } })).toBe("needs");
    expect(checklistKind({ status: "coming_soon", go_live: goLive })).toBe("ready");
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
