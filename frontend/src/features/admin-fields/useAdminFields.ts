/** The admin field list (`GET /api/admin/fields`) with the counts that keep a field from being deleted. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AdminField = components["schemas"]["AdminFieldRow"];
export type FieldName = components["schemas"]["FieldName"];

export const FIELDS_KEY = ["admin-fields"] as const;
const MAX_FIELDS = 100;

/** Every field in display order; `enabled` waits until a dialog needs the list. */
export function useAdminFields(enabled: boolean) {
  return useQuery({
    queryKey: FIELDS_KEY,
    enabled,
    staleTime: 30_000,
    queryFn: async () => (await ok(api.GET("/api/admin/fields", { params: { query: { limit: MAX_FIELDS } } }))).items,
  });
}
