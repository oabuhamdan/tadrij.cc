/** What the public may know about the deployment (`GET /api/site`), for the footer. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type SiteInfo = components["schemas"]["SiteInfo"];

/** The site info, or `null` while loading or when the call failed (the footer omits the email). */
export function useSiteInfo(): SiteInfo | null {
  const query = useQuery({
    queryKey: ["site"],
    queryFn: () => ok(api.GET("/api/site")),
    staleTime: 5 * 60_000,
  });
  return query.data ?? null;
}
