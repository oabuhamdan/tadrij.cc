import { describe, expect, it } from "vitest";
import { parseSpecialty } from "./specialtyParam";

describe("parseSpecialty", () => {
  it("accepts the four specialties", () => {
    expect(parseSpecialty("frontend")).toBe("frontend");
    expect(parseSpecialty("devops")).toBe("devops");
  });
  it("falls back to All for missing or unknown values", () => {
    expect(parseSpecialty(null)).toBeUndefined();
    expect(parseSpecialty("design")).toBeUndefined();
    expect(parseSpecialty("")).toBeUndefined();
  });
});
