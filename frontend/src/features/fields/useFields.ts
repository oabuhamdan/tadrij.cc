/** The public field list (`GET /api/fields`) the filters and onboarding chips are drawn from. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { FieldOption } from "./fieldParam";

const MAX_FIELDS = 100;

/** Every field in display order with its visible-path count. */
export function useFields() {
  return useQuery({
    queryKey: ["fields"],
    staleTime: 30_000,
    queryFn: async (): Promise<FieldOption[]> =>
      (await ok(api.GET("/api/fields", { params: { query: { limit: MAX_FIELDS } } }))).items,
  });
}
