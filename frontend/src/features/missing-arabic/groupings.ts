/** Groups the flat, route-ordered rows of the API by path, by topic or by path then topic; a group split across two pages becomes one. */
import type { MissingArabicItem } from "./useMissingArabic";

/** How the page groups the rows: one card per path, per topic, or per path with its topics inside. */
export type MissingView = "path" | "topic" | "both";
export const MISSING_VIEWS: readonly MissingView[] = ["path", "topic", "both"];

export interface PathGroup {
  path: MissingArabicItem["path"];
  items: MissingArabicItem[];
}

export interface TopicGroup {
  path: MissingArabicItem["path"];
  topic: MissingArabicItem["topic"];
  items: MissingArabicItem[];
}

/** Rows keep their order; a group appears where its key first appears. */
function group<G extends { items: MissingArabicItem[] }>(
  items: readonly MissingArabicItem[],
  keyOf: (item: MissingArabicItem) => string,
  start: (item: MissingArabicItem) => G,
): G[] {
  const groups = new Map<string, G>();
  for (const item of items) {
    const key = keyOf(item);
    const found = groups.get(key);
    if (found) found.items.push(item);
    else groups.set(key, start(item));
  }
  return [...groups.values()];
}

export function groupByPath(items: readonly MissingArabicItem[]): PathGroup[] {
  return group(items, (item) => item.path.slug, (item) => ({ path: item.path, items: [item] }));
}

/** One group per topic of a path (two paths may share a topic slug, so the path is part of the key). */
export function groupByTopic(items: readonly MissingArabicItem[]): TopicGroup[] {
  return group(
    items,
    (item) => `${item.path.slug}/${item.topic.slug}`,
    (item) => ({ path: item.path, topic: item.topic, items: [item] }),
  );
}
