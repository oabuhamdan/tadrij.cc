import { describe, expect, it } from "vitest";
import { INVITE_EMAIL_MAX, inviteEmailProblem } from "./inviteEmail";

describe("inviteEmailProblem", () => {
  it("accepts a normal address, trimmed", () => {
    expect(inviteEmailProblem("  a@b.co ")).toBeNull();
  });
  it("names an empty one", () => {
    expect(inviteEmailProblem("   ")).toBe("missing");
  });
  it("refuses a malformed one", () => {
    for (const bad of ["abc", "a@b", "a@@b.co", "a b@c.co", "@b.co", "a@b..co"]) {
      expect(inviteEmailProblem(bad)).toBe("invalid_format");
    }
  });
  it("refuses one past the limit", () => {
    expect(inviteEmailProblem(`${"a".repeat(INVITE_EMAIL_MAX)}@b.co`)).toBe("too_long");
  });
});
