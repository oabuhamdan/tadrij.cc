/**
 * What a node looks like to a visitor and how its depth ring is cut (spec: "Visitor node
 * states"). A visitor has no progress: the first topic (nothing comes before it) is available,
 * every other topic is locked, the fork and the milestone are their own signs. A signed-in
 * student's map (item 7) supplies its own state function.
 */
import type { MapNodeData } from "./mapTypes";

export type NodeState =
  | "available"
  | "locked"
  | "fork"
  | "milestone"
  | "done"
  | "forkOpen"
  | "forkDone";

/** What the server says about one node of a student's path (`NodeProgress.state`). */
export type ProgressState = "locked" | "available" | "done";

/** True for the three diamond-shaped states of a fork. */
export function isForkState(state: NodeState): boolean {
  return state === "fork" || state === "forkOpen" || state === "forkDone";
}

/** A student's state of one node: the server's word, drawn as a fork or milestone where the node is one (spec: "Node states"). */
export function studentState(
  node: MapNodeData,
  progress: ProgressState,
): NodeState {
  if (node.kind === "milestone") return "milestone";
  if (node.kind === "fork") {
    return progress === "done"
      ? "forkDone"
      : progress === "available"
        ? "forkOpen"
        : "fork";
  }
  return progress;
}

/** The visitor's state of one node. */
export function visitorState(node: MapNodeData): NodeState {
  if (node.kind === "fork") return "fork";
  if (node.kind === "milestone") return "milestone";
  return node.comes_after.length === 0 ? "available" : "locked";
}

/** The "Start here" node: the first topic that comes after nothing, in route order. */
export function startNodeSlug(nodes: readonly MapNodeData[]): string | null {
  return (
    nodes.find((node) => node.kind === "topic" && node.comes_after.length === 0)
      ?.slug ?? null
  );
}

export interface RingSegment {
  /** Distance along the circle where the arc starts. */
  offset: number;
  length: number;
  /** True when the owner has written this level; false draws the thin empty track. */
  written: boolean;
  /** True when the student completed this level; the arc is drawn amber over the track. */
  completed: boolean;
}

export const RING_RADIUS = 40;
export const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;
const GAP = 8;
const SEGMENT = (RING_CIRCUMFERENCE - 3 * GAP) / 3;
const VISIBLE = SEGMENT - 5;

/** The three ring arcs of a node with `available` written levels (design: `ring()` of RoadmapMap). */
export function ringSegments(
  available: number,
  completed: number = 0,
): RingSegment[] {
  return [0, 1, 2].map((index) => ({
    offset: 4 + index * (SEGMENT + GAP) + 2.5,
    length: VISIBLE,
    written: index < available,
    completed: index < completed,
  }));
}

/** Up to three letters standing for a topic on its node ("JavaScript" gives "JS", "Git" stays "Git"). */
export function monogram(shortTitle: string): string {
  const word = shortTitle.trim().split(/\s+/)[0] ?? "";
  if (word.length <= 3 || /^[A-Z0-9]{4}$/.test(word)) return word;
  const capitals = word.replace(/[^A-Z]/g, "");
  if (capitals.length >= 2) return capitals.slice(0, 3);
  return word.slice(0, 2).replace(/^./, (first) => first.toUpperCase());
}

/** The state word a screen reader hears: a fork is still "locked" to a visitor (design: `aria` of RoadmapMap). */
export function spokenState(
  state: NodeState,
): "available" | "locked" | "milestone" | "done" {
  if (state === "fork") return "locked";
  if (state === "forkOpen") return "available";
  if (state === "forkDone") return "done";
  return state;
}

/** The word shown in lists and chips: as spoken, except a visitor's fork keeps its own name. */
export function stateWord(
  state: NodeState,
): "available" | "locked" | "milestone" | "done" | "fork" {
  return state === "fork" ? "fork" : spokenState(state);
}
