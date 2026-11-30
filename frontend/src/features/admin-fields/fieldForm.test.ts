import { describe, expect, it } from "vitest";
import { moved, nameBody, nameProblems, NAME_MAX } from "./fieldForm";

describe("nameProblems", () => {
  it("accepts 1 and 60 characters and refuses 0 and 61", () => {
    expect(nameProblems({ ar: "م", en: "a".repeat(NAME_MAX) })).toEqual({});
    expect(nameProblems({ ar: " ", en: "a".repeat(NAME_MAX + 1) })).toEqual({ ar: "missing", en: "tooLong" });
  });

  it("refuses a second line", () => {
    expect(nameProblems({ ar: "م", en: "a\nb" })).toEqual({ en: "invalid" });
  });
});

describe("nameBody", () => {
  it("trims both names", () => {
    expect(nameBody({ ar: " م ", en: " Law " })).toEqual({ ar: "م", en: "Law" });
  });
});

describe("moved", () => {
  it("swaps with the neighbour and stays put at the ends", () => {
    expect(moved([1, 2, 3], 1, -1)).toEqual([2, 1, 3]);
    expect(moved([1, 2, 3], 1, 1)).toEqual([1, 3, 2]);
    expect(moved([1, 2, 3], 0, -1)).toEqual([1, 2, 3]);
    expect(moved([1, 2, 3], 2, 1)).toEqual([1, 2, 3]);
  });
});
