/** The mark of a stop on the path-health trail: its colour is never the only sign (design legend, O01). */

export type StopState = "good" | "watch" | "bad" | "no_data";
export type StopShape = "circle" | "square" | "diamond" | "dashed";

/** design note O01 legend: circle good, square watch, diamond needs action; no data is a dashed circle. */
export function healthShape(state: StopState): StopShape {
  switch (state) {
    case "good":
      return "circle";
    case "watch":
      return "square";
    case "bad":
      return "diamond";
    case "no_data":
      return "dashed";
  }
}

/** The stop shown first: the first that needs action, else the first to watch, else the first. */
export function defaultStop<T extends { slug: string; state: StopState }>(stops: readonly T[]): T | undefined {
  return stops.find((stop) => stop.state === "bad") ?? stops.find((stop) => stop.state === "watch") ?? stops[0];
}

/** The stop named by `?stop=` when it exists, else the default one. */
export function selectedStop<T extends { slug: string; state: StopState }>(stops: readonly T[], requested: string | null): T | undefined {
  return stops.find((stop) => stop.slug === requested) ?? defaultStop(stops);
}
