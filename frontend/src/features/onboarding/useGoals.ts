/** The paths offered as goals in question 1 (`GET /api/onboarding/goals`, public). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { GoalPath } from "./goalFilter";

const MAX_GOALS = 50;

export function useGoals() {
  return useQuery({
    queryKey: ["onboarding", "goals"],
    queryFn: async (): Promise<GoalPath[]> =>
      (await ok(api.GET("/api/onboarding/goals", { params: { query: { limit: MAX_GOALS } } }))).items,
  });
}
