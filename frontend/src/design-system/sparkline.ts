/** The stat tile's trend line (`Main.dc.html` "بطاقة رقم"): points for an SVG polyline. */

export interface SparklineBox {
  width: number;
  height: number;
  /** Space kept above the highest and below the lowest point, so the stroke is not cut. */
  pad: number;
}

/**
 * `x,y` pairs spread evenly across the width, the lowest value at the bottom and the highest at
 * the top (min-max scaling); a flat series runs along the middle. Empty below two values.
 */
export function sparklinePoints(values: readonly number[], box: SparklineBox): string {
  if (values.length < 2) return "";
  const min = Math.min(...values);
  const range = Math.max(...values) - min;
  const usable = box.height - 2 * box.pad;
  const stepX = box.width / (values.length - 1);
  return values
    .map((value, index) => {
      const y = range === 0 ? box.height / 2 : box.pad + usable * (1 - (value - min) / range);
      return `${round(index * stepX)},${round(y)}`;
    })
    .join(" ");
}

function round(n: number): number {
  return Math.round(n * 100) / 100;
}
