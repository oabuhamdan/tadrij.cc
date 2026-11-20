/** The live paths Home uses (`GET /api/paths?limit=100`, live items only): the open-path cards, the hero faces and the route picker share this one request. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type PathCardData = components["schemas"]["PathCard"];

/** The catalogue is small; one page holds every live path. */
const ALL_PATHS = 100;
/** design: P01 shows two open paths. */
export const SHOWN = 2;

export function useOpenPaths() {
  return useQuery({
    queryKey: ["landing", "paths"],
    queryFn: async () => {
      const page = await ok(api.GET("/api/paths", { params: { query: { limit: ALL_PATHS } } }));
      return page.items.filter((path) => path.status === "live");
    },
  });
}
