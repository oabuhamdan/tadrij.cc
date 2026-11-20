/** One trainer's public profile (`GET /api/trainers/{slug}`); an unknown slug rejects with an `ApiError` of status 404. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type TrainerProfileData = components["schemas"]["TrainerProfile"];

export function useTrainerProfile(slug: string) {
  return useQuery({
    queryKey: ["trainer", slug],
    queryFn: () =>
      ok(api.GET("/api/trainers/{slug}", { params: { path: { slug } } })),
    retry: false,
  });
}
