/** The AI path creation switch: read it and save it (roadmap item 28, feature ai-setting). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type AiSetting = components["schemas"]["SettingOut"];

const SETTING_KEY = ["admin-ai-paths-setting"] as const;

/** The switch and the addresses; `enabled` waits for the viewer to be an admin. */
export function useAiSetting(enabled: boolean) {
  return useQuery({
    queryKey: SETTING_KEY,
    enabled,
    queryFn: () => ok(api.GET("/api/admin/ai-paths/setting")),
  });
}

/** Saves the switch; the answer replaces the cached setting. */
export function useSetAiEnabled() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (enabled: boolean) => ok(api.PUT("/api/admin/ai-paths/setting", { body: { enabled } })),
    onSuccess: (setting) => {
      client.setQueryData(SETTING_KEY, setting);
    },
  });
}
