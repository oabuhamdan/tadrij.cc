/** The daily chart's geometry (A01, 600x220 box): two series scaled onto one shared vertical scale. */

export const CHART_BOX = { width: 600, height: 220, left: 30, right: 590, top: 20, base: 170 } as const;

const GRID_LINES = 4;

export interface ChartTick {
  value: number;
  y: number;
}

export interface ChartScale {
  /** The value at the top gridline; a multiple of 4, so every gridline label is a whole number. */
  max: number;
  /** Gridlines from the top one down; the baseline (0) is drawn separately. */
  ticks: ChartTick[];
}

export interface ChartLine {
  /** SVG path of the line, empty for an empty series. */
  line: string;
  /** SVG path of the area under the line down to the baseline, empty for an empty series. */
  area: string;
  /** Where the newest value sits, for the marker; null for an empty series. */
  last: { x: number; y: number } | null;
}

/** The scale for every series drawn together: an all-zero (or empty) window still gets 0..4. */
export function chartScale(...series: readonly (readonly number[])[]): ChartScale {
  const highest = Math.max(0, ...series.flat());
  const max = Math.max(GRID_LINES, Math.ceil(highest / GRID_LINES) * GRID_LINES);
  const ticks = Array.from({ length: GRID_LINES }, (_, index) => {
    const fraction = (GRID_LINES - index) / GRID_LINES;
    return { value: max * fraction, y: yOf(max * fraction, max) };
  });
  return { max, ticks };
}

/** The line, its area and its last point for `values` (oldest first) on a scale topping out at `max`. */
export function chartLine(values: readonly number[], max: number): ChartLine {
  if (values.length === 0) return { line: "", area: "", last: null };
  const points = values.map((value, index) => ({ x: xOf(index, values.length), y: yOf(value, max) }));
  const line = points.map((point, index) => `${index === 0 ? "M" : "L"}${round(point.x)} ${round(point.y)}`).join(" ");
  const last = points[points.length - 1] ?? { x: CHART_BOX.right, y: CHART_BOX.base };
  const first = points[0] ?? last;
  const area = `${line} L${round(last.x)} ${CHART_BOX.base} L${round(first.x)} ${CHART_BOX.base} Z`;
  return { line, area, last: { x: round(last.x), y: round(last.y) } };
}

/** A single value sits at the right edge, so "today" is always the last point. */
function xOf(index: number, count: number): number {
  if (count < 2) return CHART_BOX.right;
  return CHART_BOX.left + (index * (CHART_BOX.right - CHART_BOX.left)) / (count - 1);
}

function yOf(value: number, max: number): number {
  return CHART_BOX.base - (value / max) * (CHART_BOX.base - CHART_BOX.top);
}

function round(n: number): number {
  return Math.round(n * 10) / 10;
}
