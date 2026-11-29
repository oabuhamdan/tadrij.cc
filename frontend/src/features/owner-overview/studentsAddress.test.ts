import { describe, expect, it } from "vitest";
import { groupParam, pageParam, queryParam, studentParam } from "./studentsAddress";

describe("studentsAddress", () => {
  it("falls back to the whole cohort for an unknown group", () => {
    expect(groupParam("risk")).toBe("risk");
    expect(groupParam("bad")).toBe("all");
    expect(groupParam(null)).toBe("all");
  });

  it("trims the search and cuts it to 80 characters", () => {
    expect(queryParam("  hiba ")).toBe("hiba");
    expect(queryParam("x".repeat(81))).toHaveLength(80);
  });

  it("reads a page from 1 only", () => {
    expect(pageParam("3")).toBe(3);
    expect(pageParam("0")).toBe(1);
    expect(pageParam("-2")).toBe(1);
    expect(pageParam("x")).toBe(1);
  });

  it("reads a positive whole student id only", () => {
    expect(studentParam("12")).toBe(12);
    expect(studentParam("0")).toBeNull();
    expect(studentParam("12abc")).toBeNull();
    expect(studentParam("9999999999999999999")).toBeNull();
    expect(studentParam(null)).toBeNull();
  });
});
