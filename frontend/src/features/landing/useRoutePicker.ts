/** State of "Try your route" (P01): the live paths, the chosen destination, depth and stop. Nothing is saved or sent (note `n_depth`). */
import { useState } from "react";
import type { Depth } from "../../design-system";
import { routeNodes, type RouteNode } from "./routeNodes";
import type { PathCardData } from "./useOpenPaths";

export interface RoutePicker {
  path: PathCardData;
  depth: Depth;
  nodes: RouteNode[];
  selected: RouteNode;
  chooseDestination: (slug: string) => void;
  chooseDepth: (depth: Depth) => void;
  selectNode: (key: string) => void;
}

/** The picker's choices over `destinations` (not empty): first path, Essentials, first node by default. */
export function useRoutePicker(destinations: PathCardData[]): RoutePicker {
  const [slug, setSlug] = useState<string | null>(null);
  const [depth, setDepth] = useState<Depth>("essentials");
  const [nodeKey, setNodeKey] = useState<string | null>(null);

  const path = destinations.find((candidate) => candidate.slug === slug) ?? destinations[0];
  if (!path) throw new Error("useRoutePicker needs at least one destination");
  const nodes = routeNodes(path);
  const selected = nodes.find((node) => node.key === nodeKey) ?? nodes[0];
  if (!selected) throw new Error("a route always has a goal node");

  return {
    path,
    depth,
    nodes,
    selected,
    chooseDestination: (next) => {
      setSlug(next);
      setNodeKey(null);
    },
    chooseDepth: setDepth,
    selectNode: setNodeKey,
  };
}
