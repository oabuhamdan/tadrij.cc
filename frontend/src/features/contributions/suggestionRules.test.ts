import { describe, expect, it } from "vitest";
import { validateSuggestion } from "./suggestionRules";

const good = {
  title: "A useful guide",
  url: "https://example.org/guide",
  reason: "Clear examples",
};

describe("validateSuggestion", () => {
  it("accepts a good suggestion", () => {
    expect(validateSuggestion(good)).toEqual({});
  });

  it("checks the title and reason bounds", () => {
    expect(validateSuggestion({ ...good, title: "ab" }).title).toBe(
      "titleTooShort",
    );
    expect(validateSuggestion({ ...good, title: "abc" }).title).toBeUndefined();
    expect(validateSuggestion({ ...good, title: "a".repeat(161) }).title).toBe(
      "titleTooLong",
    );
    expect(validateSuggestion({ ...good, reason: "abcd" }).reason).toBe(
      "reasonTooShort",
    );
    expect(
      validateSuggestion({ ...good, reason: "a".repeat(301) }).reason,
    ).toBe("reasonTooLong");
    expect(validateSuggestion({ ...good, reason: "   " }).reason).toBe(
      "reasonMissing",
    );
  });

  it("refuses bidi override characters", () => {
    expect(validateSuggestion({ ...good, title: "abc‮def" }).title).toBe(
      "titleInvalid",
    );
  });

  it("allows only https links without user info", () => {
    expect(validateSuggestion({ ...good, url: "http://example.org" }).url).toBe(
      "urlInvalid",
    );
    expect(
      validateSuggestion({ ...good, url: "https://me@example.org" }).url,
    ).toBe("urlInvalid");
    expect(
      validateSuggestion({ ...good, url: "javascript:alert(1)" }).url,
    ).toBe("urlInvalid");
    expect(
      validateSuggestion({ ...good, url: "https://example.org/a b" }).url,
    ).toBe("urlInvalid");
    expect(validateSuggestion({ ...good, url: "" }).url).toBe("urlMissing");
  });
});
