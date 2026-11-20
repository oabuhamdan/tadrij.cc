/**
 * Where the route's nodes sit and the trail through them (design: P01 route drawing). Positions are
 * measured from the inline start, so CSS mirrors them in Arabic.
 */

export interface Point {
  x: number;
  y: number;
}

export const BOX = { width: 560, height: 440 } as const;
/** Space kept free around the nodes so halos and chips stay inside the box. */
const MARGIN = 44;

/** A snaking course: first node top at the inline start, then side to side down to the last at the bottom. */
export function routeLayout(count: number): Point[] {
  if (count <= 0) return [];
  const left = MARGIN;
  const right = BOX.width - MARGIN;
  const rowHeight = count === 1 ? 0 : (BOX.height - 2 * MARGIN) / (count - 1);
  return Array.from({ length: count }, (_, index) => ({
    x: index % 2 === 0 ? left : right,
    y: MARGIN + index * rowHeight,
  }));
}

const fixed = (value: number): string => value.toFixed(1);

/** A smooth SVG path through the points (Catmull-Rom turned into cubic Beziers); "" for none. */
export function trailPath(points: readonly Point[]): string {
  const [first] = points;
  if (!first) return "";
  const segments = points.slice(0, -1).map((from, index) => {
    const before = points[index - 1] ?? from;
    const to = points[index + 1] ?? from;
    const after = points[index + 2] ?? to;
    const c1 = { x: from.x + (to.x - before.x) / 6, y: from.y + (to.y - before.y) / 6 };
    const c2 = { x: to.x - (after.x - from.x) / 6, y: to.y - (after.y - from.y) / 6 };
    return `C${fixed(c1.x)} ${fixed(c1.y)} ${fixed(c2.x)} ${fixed(c2.y)} ${fixed(to.x)} ${fixed(to.y)}`;
  });
  return [`M${fixed(first.x)} ${fixed(first.y)}`, ...segments].join(" ");
}
