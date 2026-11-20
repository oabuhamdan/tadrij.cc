/** The nodes of a drawn route (P01 "Try your route"): one per step of the path, then the goal. */
import type { PathCardData } from "./useOpenPaths";

type Localized = PathCardData["steps"][number]["topics"][number]["short_title"];

export type RouteNode =
  /** A step with one topic. `number` counts stops only; `step` is the step's place on the path. */
  | { kind: "stop"; key: string; number: number; step: number; title: Localized }
  /** A step with several topics: the learner chooses one (diamond). */
  | { kind: "fork"; key: string; step: number; alternatives: Localized[] }
  /** The end of every route (flag). */
  | { kind: "goal"; key: string };

/** A node per step in order (stop for one topic, fork for several), closed by the goal. */
export function routeNodes(path: Pick<PathCardData, "steps">): RouteNode[] {
  let stops = 0;
  const nodes = path.steps.flatMap((step, index): RouteNode[] => {
    const [first, ...others] = step.topics;
    if (!first) return [];
    const key = step.topics.map((topic) => topic.slug).join("+");
    if (others.length === 0) {
      stops += 1;
      return [{ kind: "stop", key, number: stops, step: index + 1, title: first.short_title }];
    }
    return [{ kind: "fork", key, step: index + 1, alternatives: step.topics.map((topic) => topic.short_title) }];
  });
  return [...nodes, { kind: "goal", key: "goal" }];
}
