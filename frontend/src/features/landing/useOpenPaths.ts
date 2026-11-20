/** The live paths Home shows (`GET /api/paths?limit=4`, live items only). */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type PathCardData = components["schemas"]["PathCard"];

const FETCHED = 4;
/** design: P01 shows two open paths. */
export const SHOWN = 2;

export function useOpenPaths() {
  return useQuery({
    queryKey: ["landing", "paths"],
    queryFn: async () => {
      const page = await ok(api.GET("/api/paths", { params: { query: { limit: FETCHED } } }));
      return page.items.filter((path) => path.status === "live");
    },
  });
}
