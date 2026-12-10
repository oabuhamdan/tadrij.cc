/**
 * Where each node of the map is drawn. The API stores coordinates measured from the reading
 * start edge (design coordinates, canvas 900 by 580), so one layout serves both languages;
 * a path whose nodes lack coordinates gets a computed top-to-bottom layout instead.
 */

/** What the layout needs of a node: the visitor's map nodes and the editor's nodes both fit. */
export interface LayoutNode {
  slug: string;
  /** Slugs of the nodes this one comes after. */
  comes_after: readonly string[];
  map_x: number | null;
  map_y: number | null;
}

export const CANVAS_WIDTH = 900;
export const CANVAS_HEIGHT = 580;
export const NODE_SIZE = 88;
/** Free space kept beyond the outermost node when the canvas grows. */
const EDGE_MARGIN = 40;
/** Width of the phone's vertical drawing (design M02: a 390 px screen). */
export const PHONE_WIDTH = 400;

export interface Point {
  x: number;
  y: number;
}

export interface MapLayout {
  /** Node centres from the inline-start edge. */
  positions: Map<string, Point>;
  width: number;
  height: number;
}

/** The x of a start-edge distance on the physical canvas: mirrored in a right-to-left page. */
export function physicalX(
  x: number,
  dir: "ltr" | "rtl",
  width: number = CANVAS_WIDTH,
): number {
  return dir === "rtl" ? width - x : x;
}

/** Longest distance in "comes after" steps from a node with nothing before it. */
function ranksOf(nodes: readonly LayoutNode[]): Map<string, number> {
  const bySlug = new Map(nodes.map((node) => [node.slug, node]));
  const ranks = new Map<string, number>();
  const rankOf = (node: LayoutNode, seen: ReadonlySet<string>): number => {
    const known = ranks.get(node.slug);
    if (known !== undefined) return known;
    const before = node.comes_after
      .map((slug) => bySlug.get(slug))
      .filter(
        (other): other is LayoutNode =>
          other !== undefined && !seen.has(other.slug),
      );
    const rank =
      before.length === 0
        ? 0
        : 1 +
          Math.max(
            ...before.map((other) =>
              rankOf(other, new Set([...seen, node.slug])),
            ),
          );
    ranks.set(node.slug, rank);
    return rank;
  };
  nodes.forEach((node) => rankOf(node, new Set()));
  return ranks;
}

/**
 * Stored coordinates when every node has them, else rank rows (top to bottom) with nodes of a
 * rank side by side. `vertical` (phone, design M02) always computes: a narrow drawing whose
 * single nodes zigzag left and right of the middle and whose rank rows run down.
 */
export function positionsOf(
  nodes: readonly LayoutNode[],
  vertical = false,
): MapLayout {
  const stored = nodes.every(
    (node) => node.map_x !== null && node.map_y !== null,
  );
  if (stored && !vertical) {
    const points = nodes.map((node) => ({
      x: node.map_x ?? 0,
      y: node.map_y ?? 0,
    }));
    // The canvas grows to hold nodes placed beyond the design size (the API allows 0..2000).
    const reach = NODE_SIZE / 2 + EDGE_MARGIN;
    return {
      positions: new Map(
        nodes.map((node, i) => [node.slug, points[i] as Point]),
      ),
      width: Math.max(CANVAS_WIDTH, ...points.map((p) => p.x + reach)),
      height: Math.max(CANVAS_HEIGHT, ...points.map((p) => p.y + reach)),
    };
  }
  const ranks = ranksOf(nodes);
  const lanes = new Map<number, number>();
  const rankSizes = new Map<number, number>();
  nodes.forEach((node) => {
    const rank = ranks.get(node.slug) ?? 0;
    rankSizes.set(rank, (rankSizes.get(rank) ?? 0) + 1);
  });
  const width = vertical ? PHONE_WIDTH : CANVAS_WIDTH;
  const laneGap = vertical ? 190 : 220;
  const positions = new Map<string, Point>();
  nodes.forEach((node) => {
    const rank = ranks.get(node.slug) ?? 0;
    const lane = lanes.get(rank) ?? 0;
    lanes.set(rank, lane + 1);
    const size = rankSizes.get(rank) ?? 1;
    const zigzag = vertical && size === 1 ? (rank % 2 === 0 ? 70 : -70) : 0;
    positions.set(node.slug, {
      x: width / 2 + zigzag + (lane - (size - 1) / 2) * laneGap,
      y: 90 + rank * 150,
    });
  });
  const lastRank = Math.max(0, ...ranks.values());
  return {
    positions,
    width,
    height: Math.max(vertical ? 0 : CANVAS_HEIGHT, 90 + lastRank * 150 + 90),
  };
}
