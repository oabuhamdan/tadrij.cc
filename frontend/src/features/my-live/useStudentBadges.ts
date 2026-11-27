/** The numbers on the student side menu (`GET /api/me/badges`): sessions today or soon. Exported for every student page. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { PanelBadges } from "../../app/shell";
import { useViewer } from "../../app/shell";

export function useStudentBadges(): PanelBadges<"student"> {
  const { viewer } = useViewer();
  const query = useQuery({
    queryKey: ["my-live", "badges"],
    enabled: viewer?.panels.includes("student") ?? false,
    queryFn: () => ok(api.GET("/api/me/badges")),
  });
  return { live: query.data?.live ?? 0 };
}
