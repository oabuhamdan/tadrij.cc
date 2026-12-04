import { describe, expect, it } from "vitest";
import { canEnterPanel, isAdminOutsideOwnerPanel } from "./panelAccess";
import type { Panel, Viewer } from "./viewer";

const viewerWith = (...panels: Panel[]): Viewer => ({ display_name: "Test", email_verified: true, panels });

describe("canEnterPanel", () => {
  it("lets a student into the student panel only", () => {
    expect(canEnterPanel(viewerWith("student"), "student")).toBe(true);
    expect(canEnterPanel(viewerWith("student"), "owner")).toBe(false);
    expect(canEnterPanel(viewerWith("student"), "admin")).toBe(false);
  });

  it("needs the owner panel, or the admin one, for the owner panel", () => {
    expect(canEnterPanel(viewerWith("owner"), "owner")).toBe(true);
    expect(canEnterPanel(viewerWith("student", "admin"), "owner")).toBe(true);
  });

  it("needs the admin panel for the admin panel, which the owner panel does not give", () => {
    expect(canEnterPanel(viewerWith("student", "owner"), "admin")).toBe(false);
    expect(canEnterPanel(viewerWith("student", "admin"), "admin")).toBe(true);
  });

  it("marks an admin without the owner panel", () => {
    expect(isAdminOutsideOwnerPanel(viewerWith("student", "admin"))).toBe(true);
    expect(isAdminOutsideOwnerPanel(viewerWith("student", "owner", "admin"))).toBe(false);
    expect(isAdminOutsideOwnerPanel(viewerWith("student"))).toBe(false);
  });
});
