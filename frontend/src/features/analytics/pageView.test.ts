import { describe, expect, it } from "vitest";
import { pageViewAddress } from "./pageView";

describe("pageViewAddress", () => {
  it("keeps the path and the campaign tags in the page's language", () => {
    expect(pageViewAddress("/roadmaps/web-development", "?utm_source=x&utm_medium=share", "ar")).toBe(
      "/roadmaps/web-development?utm_source=x&utm_medium=share",
    );
    expect(pageViewAddress("/", "", "en")).toBe("/en");
    expect(pageViewAddress("/roadmaps", "?topic=html", "en")).toBe("/en/roadmaps?topic=html");
  });

  it("drops every other query parameter", () => {
    expect(pageViewAddress("/roadmaps", "?q=my%20name&email=a@b.c&utm_campaign=launch", "ar")).toBe("/roadmaps?utm_campaign=launch");
  });

  it("strips a progress card's token", () => {
    expect(pageViewAddress("/p/abcdefghijklmnopqrstuv", "?utm_source=wa", "en")).toBe("/en/p?utm_source=wa");
  });

  it("sends nothing for panels and account pages", () => {
    for (const path of ["/dashboard", "/my/roadmap", "/owner", "/admin/users", "/sign-in", "/sign-up", "/onboarding", "/invite/abc"]) {
      expect(pageViewAddress(path, "", "ar")).toBeNull();
    }
  });
});
