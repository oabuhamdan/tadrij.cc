import { describe, expect, it } from "vitest";
import { canSave, changed, choiceOf } from "./roleEdit";

describe("roleEdit", () => {
  it("reads trainer and admin off the role labels and ignores owner and student", () => {
    expect(choiceOf(["trainer", "owner", "student"])).toEqual({
      trainer: true,
      admin: false,
    });
    expect(choiceOf(["admin"])).toEqual({ trainer: false, admin: true });
  });

  it("sees a change in either box", () => {
    const before = { trainer: false, admin: false };
    expect(changed(before, before)).toBe(false);
    expect(changed(before, { trainer: true, admin: false })).toBe(true);
    expect(changed(before, { trainer: false, admin: true })).toBe(true);
  });

  it("allows Save only for a change with nothing pending", () => {
    const before = { trainer: false, admin: false };
    const after = { trainer: true, admin: false };
    expect(canSave(before, before, false)).toBe(false);
    expect(canSave(before, after, false)).toBe(true);
    expect(canSave(before, after, true)).toBe(false);
  });
});
