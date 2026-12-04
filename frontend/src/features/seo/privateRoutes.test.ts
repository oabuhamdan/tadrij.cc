import { describe, expect, it } from "vitest";
import { isPrivatePath } from "./privateRoutes";

describe("isPrivatePath", () => {
  it("marks panels and account pages", () => {
    for (const path of ["/dashboard", "/my/roadmap", "/owner", "/owner/editor", "/admin/users", "/onboarding", "/sign-in", "/sign-up", "/verify-email", "/forgot-password", "/reset-password", "/invite/abc", "/p/token"]) {
      expect(isPrivatePath(path), path).toBe(true);
    }
  });
  it("leaves public pages and lookalikes indexable", () => {
    for (const path of ["/", "/roadmaps", "/roadmaps/web-development", "/trainers/x", "/contact", "/mythology", "/ownership", "/pricing", "/adminx"]) {
      expect(isPrivatePath(path), path).toBe(false);
    }
  });
});
