import { describe, expect, it } from "vitest";
import {
  levelBody,
  levelIsValid,
  mayOffer,
  parseDepth,
  validateLevel,
  type LevelDraft,
  type LevelEdit,
} from "./levelRules";

const draft = (over: Partial<LevelDraft> = {}): LevelDraft => ({
  summary: { ar: "ملخص", en: "Summary" },
  hours: "10",
  checklist: [{ id: 0, ar: "شرط", en: "Condition" }],
  ...over,
});

const level = (depth: 1 | 2 | 3, offered: boolean): LevelEdit => ({
  depth,
  offered,
  state: offered ? "needs_details" : "unavailable",
  summary: null,
  hours: null,
  checklist: [],
  resources: [],
});

describe("level form rules", () => {
  it("accepts a full draft and trims it for the API", () => {
    const value = draft({ summary: { ar: " ملخص ", en: " Summary " } });
    expect(levelIsValid(value)).toBe(true);
    expect(levelBody(value).summary).toEqual({ ar: "ملخص", en: "Summary" });
  });

  it("bounds the summary at 300 characters", () => {
    expect(levelIsValid(draft({ summary: { ar: "a".repeat(300), en: "b" } }))).toBe(true);
    expect(validateLevel(draft({ summary: { ar: "a".repeat(301), en: "b" } })).summary.ar).toBe("too_long");
    expect(validateLevel(draft({ summary: { ar: " ", en: "b" } })).summary.ar).toBe("required");
  });

  it("bounds hours at 1 to 500 whole numbers", () => {
    for (const ok of ["1", "500"]) expect(levelIsValid(draft({ hours: ok }))).toBe(true);
    for (const bad of ["0", "501", "2.5", "-1", "abc"]) {
      expect(validateLevel(draft({ hours: bad })).hours).toBe("out_of_range");
    }
    expect(validateLevel(draft({ hours: "" })).hours).toBe("required");
  });

  it("rejects an empty or 201-character checklist line", () => {
    expect(levelIsValid(draft({ checklist: [{ id: 0, ar: "", en: "x" }] }))).toBe(false);
    expect(levelIsValid(draft({ checklist: [{ id: 0, ar: "a".repeat(201), en: "x" }] }))).toBe(false);
    expect(levelIsValid(draft({ checklist: [] }))).toBe(true);
  });

  it("lets a level be offered only after the one before it", () => {
    const levels = [level(1, true), level(2, false), level(3, false)];
    expect(mayOffer(levels, 1)).toBe(true);
    expect(mayOffer(levels, 2)).toBe(true);
    expect(mayOffer(levels, 3)).toBe(false);
  });

  it("reads an unknown ?level= as 1", () => {
    expect(parseDepth("3")).toBe(3);
    expect(parseDepth("9")).toBe(1);
    expect(parseDepth(null)).toBe(1);
  });
});
