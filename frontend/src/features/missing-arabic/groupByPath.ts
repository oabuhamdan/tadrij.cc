/** Groups the flat, route-ordered rows of the API by path; a path split across two pages becomes one group. */
import type { MissingArabicItem } from "./useMissingArabic";

export interface PathGroup {
  path: MissingArabicItem["path"];
  items: MissingArabicItem[];
}

/** Rows keep their order; a group appears where its path first appears. */
export function groupByPath(items: readonly MissingArabicItem[]): PathGroup[] {
  const groups = new Map<string, PathGroup>();
  for (const item of items) {
    const group = groups.get(item.path.slug);
    if (group) group.items.push(item);
    else groups.set(item.path.slug, { path: item.path, items: [item] });
  }
  return [...groups.values()];
}
