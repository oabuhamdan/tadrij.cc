/** The live paths Home uses (`GET /api/paths?limit=100`, live items only): the open-path cards, the hero faces and the route picker share this one request. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type PathCardData = components["schemas"]["PathCard"];

/** The catalogue is small; one page holds every live path. */
const ALL_PATHS = 100;
/** The home page shows a few paths: three open-path cards and three picker destinations. */
export const SHOWN = 3;

export function useOpenPaths() {
  return useQuery({
    queryKey: ["landing", "paths"],
    queryFn: async () => {
      const page = await ok(api.GET("/api/paths", { params: { query: { limit: ALL_PATHS } } }));
      return page.items.filter((path) => path.status === "live");
    },
  });
}
