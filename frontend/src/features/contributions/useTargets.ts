/** Live paths with the topics and levels a suggestion can target (`GET /api/contributions/targets`); feeds the dialog's selects. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

export function useTargets(enabled: boolean) {
  return useQuery({
    queryKey: ["contribution-targets"],
    enabled,
    queryFn: () => ok(api.GET("/api/contributions/targets")),
  });
}
