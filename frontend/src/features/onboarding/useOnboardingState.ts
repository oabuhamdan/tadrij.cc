/** The saved answers (`GET /api/onboarding`) that a revisit preselects. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

export const ONBOARDING_QUERY_KEY = ["onboarding"] as const;

export function useOnboardingState() {
  return useQuery({
    queryKey: ONBOARDING_QUERY_KEY,
    queryFn: () => ok(api.GET("/api/onboarding")),
    staleTime: 0,
    gcTime: 0,
  });
}
