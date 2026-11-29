/** The student panel's route position (O02): one dot per counted stop, the current one highlighted, and the stop named in "Now at". */

export interface PositionStop {
  slug: string;
  state: "done" | "current" | "todo";
}

export interface PositionDot {
  slug: string;
  state: PositionStop["state"];
  /** True for every dot but the last: a segment follows it, filled when the stop is done. */
  hasSegment: boolean;
}

/** One dot per stop, in route order. */
export function positionDots(stops: readonly PositionStop[]): PositionDot[] {
  return stops.map((stop, index) => ({ slug: stop.slug, state: stop.state, hasSegment: index < stops.length - 1 }));
}

/** The slug of the stop the student is at: the `current` one, else the last done one (a finished route), else null. */
export function currentStopSlug(stops: readonly PositionStop[]): string | null {
  const current = stops.find((stop) => stop.state === "current");
  if (current) return current.slug;
  const done = stops.filter((stop) => stop.state === "done");
  return done.length > 0 ? (done[done.length - 1]?.slug ?? null) : null;
}
