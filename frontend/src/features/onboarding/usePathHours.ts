/** The hours per depth of the path the learner is heading to (the goal path when live, else the first live one, as the backend suggests). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

type Hours = components["schemas"]["Hours"];

const ALL_PATHS = 100;

/** `undefined` while unknown (the depth cards then leave the hours off). */
export function usePathHours(goal: string | null): Hours | undefined {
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
  const path = live.find((candidate) => candidate.slug === goal) ?? live[0];
  return path?.hours ?? undefined;
}
