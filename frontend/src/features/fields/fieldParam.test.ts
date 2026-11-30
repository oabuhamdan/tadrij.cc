import { describe, expect, it } from "vitest";
import { chipFields, parseFieldParam, resolveField, type FieldOption } from "./fieldParam";

const field = (slug: string, path_count: number): FieldOption => ({ slug, name: { ar: slug, en: slug }, path_count });
const FIELDS = [field("software", 2), field("mechanical-engineering", 0)];

describe("parseFieldParam", () => {
  it("keeps a well-formed slug of up to 64 characters", () => {
    expect(parseFieldParam("software")).toBe("software");
    expect(parseFieldParam("a".repeat(64))).toBeDefined();
  });
  it("drops anything else", () => {
    expect(parseFieldParam(null)).toBeUndefined();
    expect(parseFieldParam("")).toBeUndefined();
    expect(parseFieldParam("<script>")).toBeUndefined();
    expect(parseFieldParam("a".repeat(65))).toBeUndefined();
  });
});

describe("resolveField", () => {
  it("accepts a known field, even one without paths", () => {
    expect(resolveField("mechanical-engineering", FIELDS)).toBe("mechanical-engineering");
  });
  it("means All for an unknown field", () => {
    expect(resolveField("bogus", FIELDS)).toBeUndefined();
    expect(resolveField(null, FIELDS)).toBeUndefined();
  });
});

describe("chipFields", () => {
  it("hides fields without paths", () => {
    expect(chipFields(FIELDS).map((item) => item.slug)).toEqual(["software"]);
  });
});
