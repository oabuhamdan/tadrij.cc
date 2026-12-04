/** Pure rules of the depth view of the editor map (feature depth-maps): what an owner sees and moves at one depth. */
import { CANVAS_HEIGHT, CANVAS_WIDTH, type Point } from "../roadmap-map/layout";
import { nodesAtDepth } from "../roadmap-map/depthView";
import type { EditorNode } from "./topicRules";

/** Map depth 0 is the base layout (every topic, nothing to drag); 1..3 are the depths. */
export type MapDepth = 0 | 1 | 2 | 3;

/** An editor node seen at a depth: its place and trail already apply that depth. */
export interface PlacedNode {
  node: EditorNode;
  comes_after: string[];
  map_x: number | null;
  map_y: number | null;
}

/** The editor's nodes as the map draws them at `depth`; depth 0 keeps all of them at their base place. */
export function placedAt(nodes: readonly EditorNode[], depth: MapDepth): PlacedNode[] {
  const adapted = nodes.map((node) => ({
    ...node,
    node,
    comes_after: node.comes_after.map((parent) => parent.slug),
  }));
  const shown = depth === 0 ? adapted.map((n) => ({ ...n, positions: [], from_depth: 1 })) : adapted;
  const placed = depth === 0 ? shown : nodesAtDepth(shown, depth);
  return placed.map((n) => ({
    node: n.node,
    comes_after: n.comes_after,
    map_x: n.map_x,
    map_y: n.map_y,
  }));
}

/** True when the node has its own place at this depth (so "Reset to base position" applies). */
export function hasOverride(node: EditorNode, depth: MapDepth): boolean {
  return depth !== 0 && node.positions.some((place) => place.depth === depth);
}

/** A dragged point kept on the drawing and rounded to whole units, as the server stores it. */
export function clampPoint(point: Point): Point {
  return {
    x: Math.round(Math.min(CANVAS_WIDTH, Math.max(0, point.x))),
    y: Math.round(Math.min(CANVAS_HEIGHT, Math.max(0, point.y))),
  };
}
