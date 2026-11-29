/** Saves the weekly goal (`PUT /api/me/weekly-goal`): the dashboard shows the new hours at once and rolls back with a toast if the save fails. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { useToast } from "../../design-system";
import type { DashboardData } from "./useDashboard";

export type WeeklyData = components["schemas"]["Weekly"];
export type GoalHours = WeeklyData["goal_hours"];
export const GOAL_CHOICES: readonly GoalHours[] = [2, 4, 6];

const DASHBOARD_KEY = ["dashboard"];

export function useWeeklyGoal() {
  const queryClient = useQueryClient();
  const toast = useToast();
  const { t } = useTranslation();

  return useMutation({
    mutationFn: (hours: GoalHours) => ok(api.PUT("/api/me/weekly-goal", { body: { hours } })),
    onMutate: async (hours) => {
      await queryClient.cancelQueries({ queryKey: DASHBOARD_KEY });
      const previous = queryClient.getQueryData<DashboardData>(DASHBOARD_KEY);
      if (previous) {
        queryClient.setQueryData<DashboardData>(DASHBOARD_KEY, {
          ...previous,
          weekly: { ...previous.weekly, goal_hours: hours, saved: true },
        });
      }
      return { previous };
    },
    onError: (error, _hours, context) => {
      if (context?.previous) queryClient.setQueryData(DASHBOARD_KEY, context.previous);
      toast.show({ message: error instanceof ApiError ? error.message : t("dashboard:weekly.failed") });
    },
    onSuccess: (weekly) => {
      queryClient.setQueryData<DashboardData>(DASHBOARD_KEY, (current) => (current ? { ...current, weekly } : current));
    },
  });
}
