import { describe, expect, it } from "vitest";
import { safeHttpsUrl } from "./safeUrl";

describe("safeHttpsUrl", () => {
  it("keeps an https address", () => {
    expect(safeHttpsUrl("https://developer.mozilla.org/en-US/")).toBe(
      "https://developer.mozilla.org/en-US/",
    );
  });

  it.each([
    "http://example.com",
    "javascript:alert(1)",
    "data:text/html,x",
    "//example.com",
    "not a url",
    "",
    null,
    undefined,
  ])("refuses %s", (value) => {
    expect(safeHttpsUrl(value)).toBeNull();
  });
});
