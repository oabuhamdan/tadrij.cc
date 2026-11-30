/** The trainer profiles that can own a path (`GET /api/admin/paths/owner-options`), for the settings dialog's selects. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

const MAX_OPTIONS = 100;

/** Loaded while a dialog needs it; the list is short and rarely changes. */
export function useOwnerOptions(enabled: boolean) {
  return useQuery({
    queryKey: ["admin-paths", "owner-options"],
    enabled,
    staleTime: 60_000,
    queryFn: async () => (await ok(api.GET("/api/admin/paths/owner-options", { params: { query: { limit: MAX_OPTIONS } } }))).items,
  });
}
