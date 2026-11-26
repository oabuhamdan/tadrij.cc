import { describe, expect, it } from "vitest";
import { CHART_BOX, chartLine, chartScale } from "./overviewChart";

describe("chartScale", () => {
  it("gives an all-zero window the scale 0 to 4", () => {
    const scale = chartScale([0, 0, 0], [0, 0, 0]);
    expect(scale.max).toBe(4);
    expect(scale.ticks.map((tick) => tick.value)).toEqual([4, 3, 2, 1]);
  });

  it("rounds the top up to a multiple of 4 from the highest value of any series", () => {
    expect(chartScale([1, 9], [2, 3]).max).toBe(12);
    expect(chartScale([16]).max).toBe(16);
  });

  it("puts the top gridline at the top of the box and the lowest above the baseline", () => {
    const scale = chartScale([8]);
    expect(scale.ticks[0]?.y).toBe(CHART_BOX.top);
    expect(scale.ticks[3]?.y).toBeLessThan(CHART_BOX.base);
  });
});

describe("chartLine", () => {
  it("draws a flat series as a horizontal line", () => {
    const { line, last } = chartLine([2, 2, 2], 4);
    const ys = [...line.matchAll(/[ML]\S+ (\S+)/g)].map((match) => match[1]);
    expect(new Set(ys).size).toBe(1);
    expect(last?.x).toBe(CHART_BOX.right);
  });

  it("puts a single maximum at the top and the others lower, ending at the last value", () => {
    const { line, last } = chartLine([0, 4, 0], 4);
    expect(line).toBe(`M${CHART_BOX.left} ${CHART_BOX.base} L310 ${CHART_BOX.top} L${CHART_BOX.right} ${CHART_BOX.base}`);
    expect(last).toEqual({ x: CHART_BOX.right, y: CHART_BOX.base });
  });

  it("closes the area down to the baseline", () => {
    const { area } = chartLine([1, 2], 4);
    expect(area.endsWith(`L${CHART_BOX.right} ${CHART_BOX.base} L${CHART_BOX.left} ${CHART_BOX.base} Z`)).toBe(true);
  });

  it("returns nothing for an empty series and the right edge for one value", () => {
    expect(chartLine([], 4)).toEqual({ line: "", area: "", last: null });
    expect(chartLine([3], 4).last?.x).toBe(CHART_BOX.right);
  });
});
