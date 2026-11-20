/** The curved line between two node centres on the physical canvas. */
import type { Point } from "./layout";

const NODE_RADIUS = 46;

/**
 * An SVG path from `from` to `to`, stopping at the edge of each node. A line leaves sideways
 * when the nodes are further apart across than down (as the design's rows), else downwards.
 */
export function edgePath(from: Point, to: Point): string {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  if (dx === 0 && dy === 0) return "";
  const sideways = Math.abs(dx) >= Math.abs(dy);
  const round = (value: number) => Math.round(value * 10) / 10;
  if (sideways) {
    const sign = Math.sign(dx);
    const start = { x: from.x + sign * NODE_RADIUS, y: from.y };
    const end = { x: to.x - sign * NODE_RADIUS, y: to.y };
    const middle = (start.x + end.x) / 2;
    return `M${round(start.x)} ${round(start.y)} C${round(middle)} ${round(start.y)} ${round(middle)} ${round(end.y)} ${round(end.x)} ${round(end.y)}`;
  }
  const sign = Math.sign(dy);
  const start = { x: from.x, y: from.y + sign * NODE_RADIUS };
  const end = { x: to.x, y: to.y - sign * NODE_RADIUS };
  const middle = (start.y + end.y) / 2;
  return `M${round(start.x)} ${round(start.y)} C${round(start.x)} ${round(middle)} ${round(end.x)} ${round(middle)} ${round(end.x)} ${round(end.y)}`;
}
