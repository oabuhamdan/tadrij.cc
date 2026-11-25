/** The hours per depth of the path the learner is heading to (the goal's live path, else the first live one). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import type { Goal } from "./onboardingFlow";

type Hours = components["schemas"]["Hours"];

/** Same table as the backend's `GOAL_PATHS` (spec feature 2). */
const GOAL_PATHS: Partial<Record<Goal, string>> = {
  web: "web-development",
  data: "data-analysis",
};
const ALL_PATHS = 100;

/** `undefined` while unknown (the depth cards then leave the hours off). */
export function usePathHours(goal: Goal | null): Hours | undefined {
  const query = useQuery({
    queryKey: ["onboarding", "paths"],
    queryFn: async () => {
      const page = await ok(
        api.GET("/api/paths", { params: { query: { limit: ALL_PATHS } } }),
      );
      return page.items.filter((path) => path.status === "live");
    },
  });
  const live = query.data ?? [];
  const slug = goal ? GOAL_PATHS[goal] : undefined;
  const path = live.find((candidate) => candidate.slug === slug) ?? live[0];
  return path?.hours ?? undefined;
}
