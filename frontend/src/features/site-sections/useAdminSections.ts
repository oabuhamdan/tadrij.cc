/** The admin list of sections and the switch that shows or hides one. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { SECTIONS_KEY, type SectionKey } from "./useSiteSections";

export type AdminSection = components["schemas"]["AdminSection"];

const ADMIN_KEY = ["admin-site-sections"] as const;

/** All seven sections as admins see them; `enabled` waits for the viewer to be an admin. */
export function useAdminSections(enabled: boolean) {
  return useQuery({
    queryKey: ADMIN_KEY,
    enabled,
    queryFn: async () => (await ok(api.GET("/api/admin/site-sections"))).items,
  });
}

/** Saves one switch; the answer replaces the row, and the public menu refreshes. */
export function useSetSectionVisible() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ key, visible }: { key: SectionKey; visible: boolean }) =>
      ok(api.PUT("/api/admin/site-sections/{key}", { params: { path: { key } }, body: { visible } })),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ADMIN_KEY });
      void client.invalidateQueries({ queryKey: SECTIONS_KEY });
    },
  });
}
