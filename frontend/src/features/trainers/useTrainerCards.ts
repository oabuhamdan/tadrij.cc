/** The trainers directory (`GET /api/trainers`), all of it in one request (the page shows at most 100). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type TrainerCardData = components["schemas"]["TrainerCard"];
const LIMIT = 100;

/** The trainers of one field, or all of them when `field` is undefined; `enabled` waits for the field to be resolved. */
export function useTrainerCards(field: string | undefined, enabled: boolean) {
  return useQuery({
    queryKey: ["trainers", field ?? "all"],
    enabled,
    queryFn: () => ok(api.GET("/api/trainers", { params: { query: { field, limit: LIMIT } } })),
  });
}
