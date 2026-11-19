/** The decorative trail of a path card (`P02-Roadmaps.dc.html`: two live shapes and a straight line). */

export interface Trail {
  /** SVG path data in a 300x160 box, starting at the top right (the Arabic reading start). */
  d: string;
  /** Dots along the trail: the first is the start, the last the goal. */
  dots: readonly (readonly [number, number])[];
}

const SHAPES: readonly Trail[] = [
  {
    d: "M270 30 C 220 30 210 80 160 80 S 90 60 70 100 S 40 140 30 140",
    dots: [[270, 30], [160, 80], [70, 100], [30, 140]],
  },
  {
    d: "M270 40 C 230 90 190 30 150 70 S 80 120 30 120",
    dots: [[270, 40], [150, 70], [90, 105], [30, 120]],
  },
];

const STRAIGHT: Trail = { d: "M270 80 C 200 80 120 80 30 80", dots: [[270, 80]] };

/** The trail for a card: a coming-soon path is a straight line with one dot; live paths pick a shape from the slug, so it never changes. */
export function trailFor(slug: string, comingSoon: boolean): Trail {
  if (comingSoon) return STRAIGHT;
  let sum = 0;
  for (const char of slug) sum += char.charCodeAt(0);
  return SHAPES[sum % SHAPES.length] ?? STRAIGHT;
}
