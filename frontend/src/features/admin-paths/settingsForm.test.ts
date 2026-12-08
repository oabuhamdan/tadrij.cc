import { describe, expect, it } from "vitest";
import { changesOf, missingForLive, problemsOf, takesDown, valuesOf } from "./settingsForm";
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
  go_live: { ready: true, missing: [], advice: [] },
};
const TODAY = "2026-11-30";

describe("changesOf", () => {
  it("sends nothing when nothing changed", () => {
    expect(changesOf(row, valuesOf(row, "status", TODAY))).toEqual({});
  });
  it("sends the field slug when another field is chosen", () => {
    expect(changesOf(row, { ...valuesOf(row, "status", TODAY), field: "data" })).toEqual({ field: "data" });
  });
  it("sends the cover link, and null to clear it", () => {
    const values = { ...valuesOf(row, "status", TODAY), cover: " https://picsum.photos/seed/x/640/360 " };
    expect(changesOf(row, values)).toEqual({ cover_url: "https://picsum.photos/seed/x/640/360" });
    const covered = { ...row, cover_url: "https://picsum.photos/seed/x/640/360" };
    expect(changesOf(covered, { ...valuesOf(covered, "status", TODAY), cover: "" })).toEqual({ cover_url: null });
  });
  it("refuses a cover link that is not https", () => {
    const values = { ...valuesOf(row, "status", TODAY), cover: "http://picsum.photos/x.png" };
    expect(problemsOf(row, values, TODAY).cover).toBe("invalid");
  });
  it("records the review at today when the review action opened the dialog", () => {
    expect(changesOf(row, valuesOf(row, "review", TODAY))).toEqual({ reviewed_on: TODAY });
  });
  it("sends the three hours together when one changes", () => {
    const values = { ...valuesOf(row, "status", TODAY), mastery: "40" };
    expect(changesOf(row, values)).toEqual({ hours: { essentials: 10, practitioner: 20, mastery: 40 } });
  });
});

describe("problemsOf", () => {
  it("accepts the row as it is", () => {
    expect(problemsOf(row, valuesOf(row, "status", TODAY), TODAY)).toEqual({});
  });
  it("refuses hours out of order, above 2000 or below 1", () => {
    const base = valuesOf(row, "status", TODAY);
    expect(problemsOf(row, { ...base, practitioner: "5" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, mastery: "2001" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, essentials: "0" }, TODAY).hours).toBe("hours");
    expect(problemsOf(row, { ...base, mastery: "2000" }, TODAY).hours).toBeUndefined();
  });
  it("lets a path without hours stay without", () => {
    const bare = { ...row, hours: null };
    expect(problemsOf(bare, valuesOf(bare, "status", TODAY), TODAY).hours).toBeUndefined();
  });
  it("refuses a review date after today or before 2020", () => {
    const base = valuesOf(row, "status", TODAY);
    expect(problemsOf(row, { ...base, reviewedOn: "2026-12-01" }, TODAY).reviewedOn).toBe("reviewFuture");
    expect(problemsOf(row, { ...base, reviewedOn: "2019-12-31" }, TODAY).reviewedOn).toBe("reviewOld");
  });
});

describe("takesDown", () => {
  it("is true only when a live path leaves live", () => {
    expect(takesDown(row, { ...valuesOf(row, "status", TODAY), status: "draft" })).toBe(true);
    expect(takesDown(row, valuesOf(row, "status", TODAY))).toBe(false);
    expect(takesDown({ ...row, status: "draft" }, { ...valuesOf(row, "status", TODAY), status: "live" })).toBe(false);
  });
});

describe("missingForLive", () => {
  const bare: AdminPath = { ...row, owner: null, audience: null, hours: null, go_live: { ready: false, missing: ["owner", "audience", "hours"], advice: [] } };
  it("lists what the row lacks", () => {
    expect(missingForLive(bare, valuesOf(bare, "status", TODAY))).toEqual(["owner", "audience", "hours"]);
  });
  it("drops audience and hours once the form fills them, never the owner", () => {
    const filled = { ...valuesOf(bare, "status", TODAY), audience: "beginner", essentials: "1", practitioner: "2", mastery: "3" };
    expect(missingForLive(bare, filled)).toEqual(["owner"]);
  });
});
