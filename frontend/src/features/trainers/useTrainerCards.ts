/** The trainers directory (`GET /api/trainers`), all of it in one request (the page shows at most 100). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import type { Specialty } from "./specialtyParam";

export type TrainerCardData = components["schemas"]["TrainerCard"];
const LIMIT = 100;

/** The trainers of one specialty, or all of them when `specialty` is undefined. */
export function useTrainerCards(specialty: Specialty | undefined) {
  return useQuery({
    queryKey: ["trainers", specialty ?? "all"],
    queryFn: () => ok(api.GET("/api/trainers", { params: { query: { specialty, limit: LIMIT } } })),
  });
}
