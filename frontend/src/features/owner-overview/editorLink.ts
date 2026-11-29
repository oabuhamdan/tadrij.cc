/** Addresses of the owner screens the overview links to; each carries `?path=` so a second owned path stays chosen. */
import { PANEL_PATHS } from "../../app/shell/sitePaths";

/** The editor, at a topic and optionally one level (the editor reads `?topic=&level=`). */
export function editorLink(path: string, topic: string, level?: number | null): string {
  const query = new URLSearchParams({ path, topic });
  if (level) query.set("level", String(level));
  return `${PANEL_PATHS.owner.editor}?${query.toString()}`;
}

/** The students page, at the stalled group or at one student. */
export function studentsLink(path: string, filter: { group: "risk" } | { student: number }): string {
  const query = new URLSearchParams({ path });
  if ("group" in filter) query.set("group", filter.group);
  else query.set("student", String(filter.student));
  return `${PANEL_PATHS.owner.students}?${query.toString()}`;
}
