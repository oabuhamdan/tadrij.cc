import { describe, expect, it } from "vitest";
import { ownerChangesOf, ownerProblemsOf, ownerValuesOf } from "./ownerForm";

const layla = { slug: "layla", name: { ar: "ليلى", en: "Layla" }, has_account: true };
const omar = { slug: "omar", name: { ar: "عمر", en: "Omar" }, has_account: true };
const row = { owner: layla, backup_owner: omar };

describe("ownerChangesOf", () => {
  it("sends nothing when nothing changed", () => {
    expect(ownerChangesOf(row, ownerValuesOf(row))).toEqual({});
  });
  it("sends only the changed owner, and null to clear the backup", () => {
    expect(ownerChangesOf(row, { owner: "omar", backup: "" })).toEqual({ owner: "omar", backup_owner: null });
  });
});

describe("ownerProblemsOf", () => {
  it("accepts the row as it is and an owner alone", () => {
    expect(ownerProblemsOf(ownerValuesOf(row))).toEqual({});
    expect(ownerProblemsOf({ owner: "layla", backup: "" })).toEqual({});
  });
  it("refuses a backup equal to the owner or without an owner", () => {
    expect(ownerProblemsOf({ owner: "layla", backup: "layla" }).backup).toBe("backupSameAsOwner");
    expect(ownerProblemsOf({ owner: "", backup: "omar" }).backup).toBe("backupWithoutOwner");
  });
});
