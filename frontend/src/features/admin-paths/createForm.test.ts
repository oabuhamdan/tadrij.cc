import { describe, expect, it } from "vitest";
import { createBody, createProblems, EMPTY_CREATE, SUMMARY_MAX, TITLE_MAX } from "./createForm";

const valid = { ...EMPTY_CREATE, titleAr: "مسار", titleEn: "Path", summaryAr: "وصف", summaryEn: "About", field: "software" };

describe("createProblems", () => {
  it("accepts a filled form", () => {
    expect(createProblems(valid)).toEqual({});
  });
  it("asks for every empty field, blanks included", () => {
    expect(Object.keys(createProblems({ ...EMPTY_CREATE, titleEn: "   " })).sort()).toEqual(["field", "summaryAr", "summaryEn", "titleAr", "titleEn"]);
  });
  it("counts the limits after trimming", () => {
    expect(createProblems({ ...valid, titleEn: `${"a".repeat(TITLE_MAX)} ` })).toEqual({});
    expect(createProblems({ ...valid, titleEn: "a".repeat(TITLE_MAX + 1) }).titleEn).toBe("tooLong");
    expect(createProblems({ ...valid, summaryAr: "a".repeat(SUMMARY_MAX + 1) }).summaryAr).toBe("tooLong");
  });
  it("refuses control characters and a line break in a title", () => {
    expect(createProblems({ ...valid, titleEn: "a\u0007b" }).titleEn).toBe("invalid");
    expect(createProblems({ ...valid, titleEn: "a\nb" }).titleEn).toBe("invalid");
    expect(createProblems({ ...valid, summaryEn: "a\nb" })).toEqual({});
  });
});

describe("createBody", () => {
  it("trims the texts", () => {
    expect(createBody({ ...valid, titleEn: "  Path  " }).title.en).toBe("Path");
  });
  it("sends the chosen field slug", () => {
    expect(createBody(valid).field).toBe("software");
  });
});
