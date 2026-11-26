/**
 * Where each node of the suggestion's map preview is drawn: the path's stored positions (or the
 * map page's computed rows when some are missing) scaled to fit the preview box, from the inline
 * start so Arabic mirrors. Layout rules come from `roadmap-map/layout`, not copied.
 */
import { physicalX, positionsOf, type Point } from "../roadmap-map/layout";
import type { MapNodeData } from "../roadmap-map/mapTypes";

export const PREVIEW_WIDTH = 334;
export const PREVIEW_HEIGHT = 190;
export const PREVIEW_MARGIN = 12;

/** Node centres by slug on the physical preview box. */
export function previewLayout(
  nodes: readonly MapNodeData[],
  dir: "ltr" | "rtl",
): Map<string, Point> {
  const { positions } = positionsOf(nodes);
  const points = [...positions.values()];
  const result = new Map<string, Point>();
  if (points.length === 0) return result;
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  const [minX, maxX] = [Math.min(...xs), Math.max(...xs)];
  const [minY, maxY] = [Math.min(...ys), Math.max(...ys)];
  const innerWidth = PREVIEW_WIDTH - 2 * PREVIEW_MARGIN;
  const innerHeight = PREVIEW_HEIGHT - 2 * PREVIEW_MARGIN;
  const spanX = maxX - minX;
  const spanY = maxY - minY;
  const scale = Math.min(
    spanX > 0 ? innerWidth / spanX : Infinity,
    spanY > 0 ? innerHeight / spanY : Infinity,
  );
  const fit = Number.isFinite(scale) ? scale : 1;
  const offsetX = (PREVIEW_WIDTH - spanX * fit) / 2;
  const offsetY = (PREVIEW_HEIGHT - spanY * fit) / 2;
  positions.forEach((point, slug) => {
    result.set(slug, {
      x: physicalX(offsetX + (point.x - minX) * fit, dir, PREVIEW_WIDTH),
      y: offsetY + (point.y - minY) * fit,
    });
  });
  return result;
}
