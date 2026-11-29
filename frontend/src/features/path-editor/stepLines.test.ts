import { describe, expect, it } from "vitest";
import { parseSteps, stepsText } from "./stepLines";

describe("parseSteps", () => {
  it("takes one step per non-blank line", () => {
    expect(parseSteps("Watch\n\n  Build  \r\nShip")).toEqual(["Watch", "Build", "Ship"]);
  });

  it("strips a leading 1. or 1) numbering", () => {
    expect(parseSteps("1. Watch\n2) Build\n10.Ship")).toEqual(["Watch", "Build", "Ship"]);
  });

  it("keeps a number that is part of the sentence", () => {
    expect(parseSteps("3 videos first\nRead chapter 2.")).toEqual(["3 videos first", "Read chapter 2."]);
  });

  it("is empty for blank text", () => {
    expect(parseSteps(" \n\n")).toEqual([]);
  });
});

describe("stepsText", () => {
  it("round-trips with parseSteps", () => {
    const steps = ["Watch", "Build"];
    expect(parseSteps(stepsText(steps))).toEqual(steps);
    expect(stepsText([])).toBe("");
  });
});
