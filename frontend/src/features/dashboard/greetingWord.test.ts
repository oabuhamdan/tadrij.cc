import { describe, expect, it } from "vitest";
import { greetingWord } from "./greetingWord";

describe("greetingWord", () => {
  it("switches at 12:00 and 18:00", () => {
    expect(greetingWord(11)).toBe("morning"); // 11:59
    expect(greetingWord(12)).toBe("afternoon"); // 12:00
    expect(greetingWord(17)).toBe("afternoon"); // 17:59
    expect(greetingWord(18)).toBe("evening"); // 18:00
  });
});
