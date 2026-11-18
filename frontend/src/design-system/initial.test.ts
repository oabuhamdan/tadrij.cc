import { describe, expect, it } from "vitest";
import { initialOf } from "./initial";

describe("initialOf", () => {
  it("takes the first Arabic letter", () => {
    expect(initialOf("نور سليمان")).toBe("ن");
  });

  it("uppercases a Latin first letter and skips leading spaces", () => {
    expect(initialOf("  layla Haddad")).toBe("L");
  });

  it("keeps a whole emoji grapheme", () => {
    expect(initialOf("👩‍💻 Rana")).toBe("👩‍💻");
  });

  it("is empty for an empty or blank name", () => {
    expect(initialOf("")).toBe("");
    expect(initialOf("   ")).toBe("");
  });
});
