/** The i18n key naming each panel ("Student panel", "Path owner panel", "General admin"). */
import type { Panel } from "./viewer";

export const PANEL_LABEL_KEY: Record<Panel, string> = {
  student: "app:panels.student",
  owner: "app:panels.owner",
  admin: "app:panels.admin",
};
