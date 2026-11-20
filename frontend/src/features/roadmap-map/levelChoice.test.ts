import { describe, expect, it } from "vitest";
import { chosenDepth, parseLevel, tabStatus } from "./levelChoice";

describe("levelChoice", () => {
  it("parses only real depths", () => {
    expect(parseLevel("mastery")).toBe("mastery");
    expect(parseLevel("expert")).toBeNull();
    expect(parseLevel(null)).toBeNull();
  });

  it("opens the try-out depth, cut back to the levels written", () => {
    expect(chosenDepth(null, "mastery", 3)).toBe("mastery");
    expect(chosenDepth(null, "mastery", 1)).toBe("essentials");
    expect(chosenDepth(null, "practitioner", 0)).toBe("essentials");
  });

  it("an explicit level wins, even one not written yet", () => {
    expect(chosenDepth("mastery", "essentials", 1)).toBe("mastery");
  });

  it("marks the target, the available and the coming-soon tabs", () => {
    expect(tabStatus("practitioner", "practitioner", 2)).toBe("target");
    expect(tabStatus("essentials", "practitioner", 2)).toBe("available");
    expect(tabStatus("mastery", "practitioner", 2)).toBe("comingSoon");
    expect(tabStatus("mastery", "mastery", 2)).toBe("comingSoon");
  });
});
