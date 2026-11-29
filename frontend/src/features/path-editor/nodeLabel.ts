/** The spoken name of a node on the map and in the list: its title and how many of its 3 levels are written (design O03: "<title>, <n> of 3 levels"). */
import type { TFunction } from "i18next";
import type { EditorNode } from "./topicRules";

export function nodeLabel(t: TFunction, node: EditorNode, title: string): string {
  return node.kind === "topic"
    ? t("map.nodeLabel", { title, n: node.levels_available })
    : t(`map.nodeLabelKind.${node.kind}`, { title });
}
