/**
 * The map as it looks at one depth (feature depth-maps). The API sends every node once, with
 * `from_depth` and per-depth `positions`; this derives what a depth shows: topics that appear
 * only from a deeper depth are dropped, the "comes after" trail bypasses them (their
 * predecessors connect to their successors) and a node sits at that depth's position, else its
 * base one. Mirrors `depth_trail.py` on the server, so no request is needed to switch depth.
 */
import { DEPTHS, type Depth } from "../../design-system";
import type { MapNodeData, PathMapData } from "./mapTypes";

/** 1 for essentials, 2 for practitioner, 3 for mastery: the number the API stores. */
export function depthNumber(depth: Depth): number {
  return DEPTHS.indexOf(depth) + 1;
}

/** What the depth rules need of a node: the visitor's map nodes and the editor's (via an adapter) both fit. */
export interface DepthNode {
  slug: string;
  from_depth: number;
  comes_after: readonly string[];
  map_x: number | null;
  map_y: number | null;
  positions: readonly { depth: number; map_x: number; map_y: number }[];
}

/** The nodes visible at `depth` (1..3), with the trail and positions of that depth. */
export function nodesAtDepth<T extends DepthNode>(
  nodes: readonly T[],
  depth: number,
): T[] {
  const bySlug = new Map(nodes.map((node) => [node.slug, node]));
  const shown = (node: DepthNode) => node.from_depth <= depth;

  /** The nearest visible predecessors of a node: a hidden one is replaced by its own. */
  const visibleBefore = (slug: string, seen: Set<string>): string[] => {
    const node = bySlug.get(slug);
    if (!node || seen.has(slug)) return [];
    if (shown(node)) return [slug];
    seen.add(slug);
    return node.comes_after.flatMap((before) => visibleBefore(before, seen));
  };

  return nodes.filter(shown).map((node) => {
    const override = node.positions.find((place) => place.depth === depth);
    return {
      ...node,
      comes_after: [
        ...new Set(
          node.comes_after.flatMap((before) =>
            visibleBefore(before, new Set()),
          ),
        ),
      ],
      map_x: override ? override.map_x : node.map_x,
      map_y: override ? override.map_y : node.map_y,
    };
  });
}

/** Drops the nodes the server marked hidden for a student's target depth. */
export function withoutHidden(
  nodes: readonly MapNodeData[],
  hidden: ReadonlySet<string>,
): MapNodeData[] {
  return nodes.filter((node) => !hidden.has(node.slug));
}

/** The path with only what `depth` shows; `topic_count` counts the shown topics like the server does. */
export function pathWithNodes(
  path: PathMapData,
  nodes: readonly MapNodeData[],
): PathMapData {
  return {
    ...path,
    nodes: [...nodes],
    topic_count: nodes.filter((node) => node.kind === "topic").length,
  };
}
