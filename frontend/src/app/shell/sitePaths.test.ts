import { describe, expect, it } from "vitest";
import { onboardingHref, signUpHref } from "./sitePaths";

describe("tried route links", () => {
  it("add path and depth when given", () => {
    expect(onboardingHref({ path: "data-analysis", depth: "mastery" })).toBe("/onboarding?path=data-analysis&depth=mastery");
    expect(signUpHref({ path: "web-development", depth: "practitioner" })).toBe("/sign-up?path=web-development&depth=practitioner");
  });
  it("leave out what is missing", () => {
    expect(onboardingHref()).toBe("/onboarding");
    expect(signUpHref({ depth: "essentials" })).toBe("/sign-up?depth=essentials");
    expect(signUpHref({ path: null, depth: null })).toBe("/sign-up");
  });
});
