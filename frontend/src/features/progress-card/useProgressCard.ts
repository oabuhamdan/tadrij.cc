/** The public card behind a token (`GET /api/progress-cards/{token}`); a 404 is the "unavailable" state, not an error. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { ApiError } from "../../api/ApiError";

/** True when the card is unknown, malformed or turned off (one answer for all three). */
export function isCardNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404 && error.code === "card_not_found";
}

export function useProgressCard(token: string) {
  return useQuery({
    queryKey: ["progress-card", token],
    queryFn: () => ok(api.GET("/api/progress-cards/{token}", { params: { path: { token } } })),
    retry: (count, error) => !isCardNotFound(error) && count < 1,
    staleTime: 0,
    gcTime: 0,
  });
}
