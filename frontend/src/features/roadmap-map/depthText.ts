/** How many levels a node offers, as the list view says it (design: `depthTxt`). */
import type { MapNodeData } from "./mapTypes";

export interface DepthText {
  key: "none" | "essentialsOnly" | "levels" | "comingSoon";
  count: number;
}

/** The depth line of a node: "—" for fork and milestone, "Essentials only for now", "N levels". */
export function depthText(node: MapNodeData): DepthText {
  if (node.kind !== "topic") return { key: "none", count: 0 };
  if (node.available_levels <= 0) return { key: "comingSoon", count: 0 };
  if (node.available_levels === 1) return { key: "essentialsOnly", count: 1 };
  return { key: "levels", count: node.available_levels };
}
