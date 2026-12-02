import { describe, expect, it } from "vitest";
import { basenameFor, languageOfPath, twinPath } from "./languagePrefix";

describe("languageOfPath", () => {
  it("reads English only from the whole /en segment", () => {
    expect(languageOfPath("/")).toBe("ar");
    expect(languageOfPath("/roadmaps")).toBe("ar");
    expect(languageOfPath("/en")).toBe("en");
    expect(languageOfPath("/en/")).toBe("en");
    expect(languageOfPath("/en/roadmaps/x?topic=y#z")).toBe("en");
    expect(languageOfPath("/english")).toBe("ar");
    expect(languageOfPath("/enroll")).toBe("ar");
  });
});

describe("basenameFor", () => {
  it("is /en for English and the root for Arabic", () => {
    expect(basenameFor("en")).toBe("/en");
    expect(basenameFor("ar")).toBe("/");
  });
});

describe("twinPath", () => {
  it("adds the prefix for English and keeps search and hash", () => {
    expect(twinPath("/", "en")).toBe("/en");
    expect(twinPath("/?a=1", "en")).toBe("/en?a=1");
    expect(twinPath("/roadmaps/x?topic=y#z", "en")).toBe("/en/roadmaps/x?topic=y#z");
  });
  it("removes the prefix for Arabic and keeps search and hash", () => {
    expect(twinPath("/en", "ar")).toBe("/");
    expect(twinPath("/en/", "ar")).toBe("/");
    expect(twinPath("/en/roadmaps/x?topic=y#z", "ar")).toBe("/roadmaps/x?topic=y#z");
  });
  it("leaves an address already in that language, and lookalike prefixes, alone", () => {
    expect(twinPath("/en/roadmaps", "en")).toBe("/en/roadmaps");
    expect(twinPath("/roadmaps", "ar")).toBe("/roadmaps");
    expect(twinPath("/enroll", "en")).toBe("/en/enroll");
    expect(twinPath("/english/a", "ar")).toBe("/english/a");
  });
});
