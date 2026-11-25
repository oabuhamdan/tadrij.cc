/**
 * Zoom and pan of the map, as pure functions. A `Viewport` places the drawing in its box: a
 * drawing point `p` shows at `p * scale + (x, y)` from the box's top-left corner (physical
 * pixels, whatever the reading direction). Source: design note "Map zoom & pan".
 */
import type { Point } from "./layout";

export const MIN_SCALE = 0.6;
export const MAX_SCALE = 1.6;
/** How much of the drawing must stay inside the box when panning, in pixels. */
export const KEEP_VISIBLE = 96;

export interface Viewport {
  scale: number;
  x: number;
  y: number;
}

export interface Size {
  width: number;
  height: number;
}

export interface Rect extends Point, Size {}

export function clampScale(scale: number): number {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale));
}

/** Zoom by `factor` keeping the drawing point under `point` (box coordinates) where it is. */
export function zoomAround(
  state: Viewport,
  factor: number,
  point: Point,
): Viewport {
  const scale = clampScale(state.scale * factor);
  const ratio = scale / state.scale;
  return {
    scale,
    x: point.x - (point.x - state.x) * ratio,
    y: point.y - (point.y - state.y) * ratio,
  };
}

/** The whole drawing inside the box, centred, as large as the zoom limits allow. */
export function fit(content: Size, view: Size): Viewport {
  const scale = clampScale(
    Math.min(view.width / content.width, view.height / content.height),
  );
  return centred(content, view, scale);
}

/** The drawing as wide as the box (phone), from its top. */
export function fitWidth(content: Size, view: Size): Viewport {
  const scale = clampScale(view.width / content.width);
  return { scale, x: (view.width - content.width * scale) / 2, y: 0 };
}

function centred(
  content: Size,
  view: Size,
  scale: Viewport["scale"],
): Viewport {
  return {
    scale,
    x: (view.width - content.width * scale) / 2,
    y: (view.height - content.height * scale) / 2,
  };
}

/** The drawing point `point` in the middle of the box at `scale`. */
export function centerOn(point: Point, view: Size, scale: number): Viewport {
  const clamped = clampScale(scale);
  return {
    scale: clamped,
    x: view.width / 2 - point.x * clamped,
    y: view.height / 2 - point.y * clamped,
  };
}

/** Along one axis: the offset that keeps `keep` pixels of a drawing `length` long inside a box `box` long. */
function clampAxis(offset: number, length: number, box: number, keep: number) {
  const margin = Math.min(keep, length, box);
  return Math.min(box - margin, Math.max(margin - length, offset));
}

/** Keeps part of the drawing visible: it can never be pushed out of the box. */
export function clampPan(
  state: Viewport,
  content: Size,
  view: Size,
  keep: number = KEEP_VISIBLE,
): Viewport {
  return {
    scale: state.scale,
    x: clampAxis(state.x, content.width * state.scale, view.width, keep),
    y: clampAxis(state.y, content.height * state.scale, view.height, keep),
  };
}

/** Along one axis: no empty strip when the drawing is larger than the box, centred when it is smaller. */
function coverAxis(offset: number, length: number, box: number) {
  if (length <= box) return (box - length) / 2;
  return Math.min(0, Math.max(box - length, offset));
}

/** Like a page scrolled to a spot: the drawing always covers the box where it is large enough. Used to settle on a start position. */
export function coverView(
  state: Viewport,
  content: Size,
  view: Size,
): Viewport {
  return {
    scale: state.scale,
    x: coverAxis(state.x, content.width * state.scale, view.width),
    y: coverAxis(state.y, content.height * state.scale, view.height),
  };
}

export function panBy(state: Viewport, dx: number, dy: number): Viewport {
  return { ...state, x: state.x + dx, y: state.y + dy };
}

/** The smallest pan that brings `target` (drawing coordinates) fully into the box with `padding` around it. */
export function panIntoView(
  state: Viewport,
  target: Rect,
  view: Size,
  padding = 24,
): Viewport {
  const shift = (
    start: number,
    length: number,
    offset: number,
    box: number,
  ) => {
    const from = start * state.scale + offset;
    const to = from + length * state.scale;
    if (from < padding) return padding - from;
    if (to > box - padding) return Math.max(box - padding - to, padding - from);
    return 0;
  };
  return panBy(
    state,
    shift(target.x, target.width, state.x, view.width),
    shift(target.y, target.height, state.y, view.height),
  );
}
