import { describe, expect, it } from "vitest";
import { changesOf, problemsOf, takesDown, valuesOf } from "./settingsForm";
import type { AdminPath } from "./useAdminPaths";

const layla = { slug: "layla", name: { ar: "ليلى", en: "Layla" }, has_account: true };
const omar = { slug: "omar", name: { ar: "عمر", en: "Omar" }, has_account: true };
const row: AdminPath = {
  slug: "web",
  title: { ar: "ويب", en: "Web" },
  status: "live",
  cover_url: null,
  field: { slug: "software", name: { ar: "البرمجيات", en: "Software" } },
  owner: layla,
  backup_owner: omar,
  audience: "beginner",
  hours: { essentials: 10, practitioner: 20, mastery: 30 },
  last_reviewed_on: "2026-07-03",
  review_overdue: true,
  review_overdue_days: 19,
  students: 5,
  topics: 9,
};
const TODAY = "2026-11-30";

describe("changesOf", () => {
  it("sends nothing when nothing changed", () => {
    expect(changesOf(row, valuesOf(row, "change", TODAY))).toEqual({});
  });
  it("sends the field slug when another field is chosen", () => {
    expect(changesOf(row, { ...valuesOf(row, "change", TODAY), field: "data" })).toEqual({ field: "data" });
  });
  it("sends the cover link, and null to clear it", () => {
    const values = { ...valuesOf(row, "change", TODAY), cover: " https://picsum.photos/seed/x/640/360 " };
    expect(changesOf(row, values)).toEqual({ cover_url: "https://picsum.photos/seed/x/640/360" });
    const covered = { ...row, cover_url: "https://picsum.photos/seed/x/640/360" };
    expect(changesOf(covered, { ...valuesOf(covered, "change", TODAY), cover: "" })).toEqual({ cover_url: null });
  });
  it("refuses a cover link that is not https", () => {
    const values = { ...valuesOf(row, "change", TODAY), cover: "http://picsum.photos/x.png" };
    expect(problemsOf(row, values, TODAY).cover).toBe("invalid");
  });
  it("sends only the changed owner, and null to clear the backup", () => {
    const values = { ...valuesOf(row, "change", TODAY), owner: "omar", backup: "" };
    expect(changesOf(row, values)).toEqual({ owner: "omar", backup_owner: null });
  });
  it("records the review at today when the review action opened the dialog", () => {
    expect(changesOf(row, valuesOf(row, "review", TODAY))).toEqual({ reviewed_on: TODAY });
  });
  it("sends the three hours together when one changes", () => {
    const values = { ...valuesOf(row, "change", TODAY), mastery: "40" };
    expect(changesOf(row, values)).toEqual({ hours: { essentials: 10, practitioner: 20, mastery: 40 } });
  });
});

describe("problemsOf", () => {
  it("accepts the row as it is", () => {
    expect(problemsOf(row, valuesOf(row, "change", TODAY), TODAY)).toEqual({});
  });
  it("refuses a backup equal to the owner or without an owner", () => {
    expect(problemsOf(row, { ...valuesOf(row, "change", TODAY), backup: "layla" }, TODAY).backup).toBe("backupSameAsOwner");
    expect(problemsOf(row, { ...valuesOf(row, "change", TODAY), owner: "" }, TODAY).backup).toBe("backupWithoutOwner");
  });
  it("refuses hours out of order, above 2000 or below 1", () => {
    const base = valuesOf(row, "change", TODAY);
    expect(problemsOf(row, { ...base, practitioner: "5" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, mastery: "2001" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, essentials: "0" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, mastery: "2000" }, TODAY).hours).toBeUndefined();
  });
  it("lets a path without hours stay without", () => {
    const bare = { ...row, hours: null };
    expect(problemsOf(bare, valuesOf(bare, "change", TODAY), TODAY).hours).toBeUndefined();
  });
  it("refuses a review date after today or before 2020", () => {
    const base = valuesOf(row, "change", TODAY);
    expect(problemsOf(row, { ...base, reviewedOn: "2026-12-01" }, TODAY).reviewedOn).toBe("reviewFuture");
    expect(problemsOf(row, { ...base, reviewedOn: "2019-12-31" }, TODAY).reviewedOn).toBe("reviewOld");
  });
});

describe("takesDown", () => {
  it("is true only when a live path leaves live", () => {
    expect(takesDown(row, { ...valuesOf(row, "change", TODAY), status: "draft" })).toBe(true);
    expect(takesDown(row, valuesOf(row, "change", TODAY))).toBe(false);
    expect(takesDown({ ...row, status: "draft" }, { ...valuesOf(row, "change", TODAY), status: "live" })).toBe(false);
  });
});
