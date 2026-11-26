import { describe, expect, it } from "vitest";
import { NEXT_MAX_LENGTH, safeNext, signUpArrival, withNext } from "./safeNext";

describe("safeNext", () => {
  it.each(["/", "/roadmaps", "/courses/web?tab=lessons#l3", "/my/roadmap"])("accepts the in-app path %s", (path) => {
    expect(safeNext(path)).toBe(path);
  });

  it.each([
    ["missing", null],
    ["empty", ""],
    ["protocol-relative", "//evil.example"],
    ["backslash host", "/\\evil.example"],
    ["backslash later", "/a\\b"],
    ["absolute URL", "https://evil.example/"],
    ["javascript scheme", "javascript:alert(1)"],
    ["relative path", "roadmaps"],
    ["control character", "/road\nmaps"],
    ["delete character", "/road\u007fmaps"],
    ["sign-in page", "/sign-in"],
    ["sign-in with query", "/sign-in?next=/x"],
    ["sign-up page", "/sign-up"],
    ["sign-up with slash", "/sign-up/"],
  ])("refuses a %s value", (_name, value) => {
    expect(safeNext(value)).toBeNull();
  });

  it("accepts 512 characters and refuses 513", () => {
    const at = `/${"a".repeat(NEXT_MAX_LENGTH - 1)}`;
    expect(safeNext(at)).toBe(at);
    expect(safeNext(`${at}a`)).toBeNull();
  });
});

describe("withNext", () => {
  it("keeps a safe next and drops an unsafe one", () => {
    expect(withNext("/sign-in", "/courses/web?x=1")).toBe("/sign-in?next=%2Fcourses%2Fweb%3Fx%3D1");
    expect(withNext("/sign-in", "//evil.example")).toBe("/sign-in");
    expect(withNext("/sign-in", null)).toBe("/sign-in");
  });
});

describe("signUpArrival", () => {
  it("returns only an invitation path", () => {
    expect(signUpArrival("/invite/abc123")).toBe("/invite/abc123");
    expect(signUpArrival("/courses/web")).toBeNull();
    expect(signUpArrival("/invite/")).toBeNull();
    expect(signUpArrival("/invite/a/b")).toBeNull();
    expect(signUpArrival("//invite/abc")).toBeNull();
    expect(signUpArrival(null)).toBeNull();
  });
});
