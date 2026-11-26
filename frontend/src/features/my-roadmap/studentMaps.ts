/** Turns the server's progress into what the map and list draw: a state per node and the depths completed per node. */
import type { MapNodeData } from "../roadmap-map/mapTypes";
import { studentState, type NodeState } from "../roadmap-map/nodeState";
import type { ProgressData } from "./types";

export interface StudentMaps {
  states: Map<string, NodeState>;
  completedDepths: Map<string, string[]>;
}

/** A node missing from the progress (a stale cache) is shown locked rather than guessed. */
export function studentMaps(
  nodes: readonly MapNodeData[],
  progress: ProgressData,
): StudentMaps {
  const byNode = new Map(progress.nodes.map((item) => [item.slug, item]));
  const states = new Map<string, NodeState>();
  const completedDepths = new Map<string, string[]>();
  for (const node of nodes) {
    const item = byNode.get(node.slug);
    states.set(node.slug, studentState(node, item?.state ?? "locked"));
    completedDepths.set(node.slug, item?.completed_depths ?? []);
  }
  return { states, completedDepths };
}

/** The first node (map order) that was locked before and is open now: what completing a level unlocked. */
export function newlyAvailable(
  nodes: readonly MapNodeData[],
  before: ProgressData,
  after: ProgressData,
): MapNodeData | null {
  const stateBefore = new Map(before.nodes.map((n) => [n.slug, n.state]));
  const opened = new Set(
    after.nodes
      .filter((n) => n.state === "available" && stateBefore.get(n.slug) === "locked")
      .map((n) => n.slug),
  );
  return nodes.find((node) => opened.has(node.slug)) ?? null;
}
