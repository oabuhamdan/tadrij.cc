/** Pure rules of the topic map, mirroring the server's (`topics_service`): who a node may come after, and what a title needs. */
import type { components } from "../../api/schema";

export type EditorNode = components["schemas"]["EditorNode"];
export type NodeKind = EditorNode["kind"];

export const MAX_TITLE = 120;
export const LEVELS_PER_TOPIC = 3;

export type TitleErrorCode = "required" | "too_long";
export interface TitleDraft {
  ar: string;
  en: string;
}
export type TitleErrors = Partial<Record<keyof TitleDraft, TitleErrorCode>>;

/** The slug of the one node this node comes after, or null for the first topic. */
export const parentSlugOf = (node: EditorNode): string | null =>
  node.comes_after[0]?.slug ?? null;

/** Every node that comes after `slug`, directly or through others. */
export function descendantsOf(
  nodes: readonly EditorNode[],
  slug: string,
): Set<string> {
  const found = new Set<string>();
  const queue = [slug];
  for (let next = queue.shift(); next !== undefined; next = queue.shift()) {
    for (const node of nodes) {
      if (parentSlugOf(node) !== next || found.has(node.slug)) continue;
      found.add(node.slug);
      queue.push(node.slug);
    }
  }
  return found;
}

/** A fork or milestone must come after a topic; a topic may come after any node. */
const mayComeAfter = (kind: NodeKind, parent: EditorNode): boolean =>
  kind === "topic" || parent.kind === "topic";

/** The nodes an existing node may come after: not itself, not what comes after it. */
export function parentOptions(
  nodes: readonly EditorNode[],
  node: EditorNode,
): EditorNode[] {
  const below = descendantsOf(nodes, node.slug);
  return nodes.filter(
    (other) =>
      other.slug !== node.slug &&
      !below.has(other.slug) &&
      mayComeAfter(node.kind, other),
  );
}

/** The nodes a new node of `kind` may come after. */
export function newParentOptions(
  nodes: readonly EditorNode[],
  kind: NodeKind,
): EditorNode[] {
  return nodes.filter((other) => mayComeAfter(kind, other));
}

/** Only a topic can be the first one, and only while no other node is first. */
export function canBeFirst(
  nodes: readonly EditorNode[],
  node: EditorNode,
): boolean {
  if (node.kind !== "topic") return false;
  return nodes.every(
    (other) => other.slug === node.slug || other.comes_after.length > 0,
  );
}

/** What is wrong with each language's title (1 to 120 characters after trimming). */
export function validateTitle(title: TitleDraft): TitleErrors {
  const errors: TitleErrors = {};
  for (const lang of ["ar", "en"] as const) {
    const length = title[lang].trim().length;
    if (length === 0) errors[lang] = "required";
    else if (length > MAX_TITLE) errors[lang] = "too_long";
  }
  return errors;
}

export const hasTitleErrors = (errors: TitleErrors): boolean =>
  errors.ar !== undefined || errors.en !== undefined;

/** The title as the API takes it: both languages trimmed. */
export const trimmedTitle = (title: TitleDraft): TitleDraft => ({
  ar: title.ar.trim(),
  en: title.en.trim(),
});
