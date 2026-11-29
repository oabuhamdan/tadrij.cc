/** The small square at the start of a node: its first letter, a diamond for a fork, a flag for a milestone. */
import { initialOf } from "../../design-system";
import styles from "./NodeTile.module.css";
import type { EditorNode } from "./topicRules";

export function NodeTile({ node, selected }: { node: EditorNode; selected: boolean }) {
  const sign = node.kind === "fork" ? "◇" : node.kind === "milestone" ? "⚑" : initialOf(node.title.en);
  return (
    <span
      className={`${styles.tile} ${styles[node.kind]} ${selected ? styles.selected : ""}`}
      aria-hidden="true"
    >
      {sign}
    </span>
  );
}
