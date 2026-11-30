/** Which panels a viewer may open; pure, so `viewer.ts` re-exports it and Vitest runs it without the API client. */
import type { Panel, Viewer } from "./viewer";

/** Whether the viewer may open `panel`'s screens: an admin also enters the owner panel (admin-content spec, feature 5). */
export function canEnterPanel(viewer: Viewer, panel: Panel): boolean {
  if (viewer.panels.includes(panel)) return true;
  return panel === "owner" && viewer.panels.includes("admin");
}

/** An admin without the owner panel opens owner pages for a path of their choosing, named in `?path=`. */
export function isAdminOutsideOwnerPanel(viewer: Viewer): boolean {
  return viewer.panels.includes("admin") && !viewer.panels.includes("owner");
}
