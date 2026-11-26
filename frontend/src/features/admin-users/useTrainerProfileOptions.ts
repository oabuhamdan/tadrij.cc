/** The trainer profiles no account runs yet (`GET /api/admin/trainer-profiles`), for the invite form's select. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type ProfileOption = components["schemas"]["ProfileOption"];

/** Fetched only while the dialog is open (`enabled`); a failure leaves invitation by email possible. */
export function useTrainerProfileOptions(enabled: boolean) {
  return useQuery({
    queryKey: ["admin-trainer-profiles"],
    enabled,
    gcTime: 0,
    queryFn: async () =>
      (await ok(api.GET("/api/admin/trainer-profiles", { params: { query: { limit: 100 } } }))).items,
  });
}
