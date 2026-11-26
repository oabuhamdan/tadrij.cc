/** Which path the page shows: `?path=<slug>` if given, else the server's choice (`GET /api/me/roadmap`). */
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { api, ok } from "../../api/client";

export interface CurrentPath {
  /** Null while unknown, or when no path is live. */
  slug: string | null;
  isPending: boolean;
  isError: boolean;
  retry: () => void;
}

export function useCurrentPath(enabled: boolean): CurrentPath {
  const [params] = useSearchParams();
  const asked = params.get("path");
  const query = useQuery({
    queryKey: ["me-roadmap"],
    queryFn: () => ok(api.GET("/api/me/roadmap")),
    enabled: enabled && asked === null,
  });
  if (asked !== null) {
    return { slug: asked, isPending: false, isError: false, retry: () => undefined };
  }
  return {
    slug: query.data?.slug ?? null,
    isPending: query.isPending,
    isError: query.isError,
    retry: () => void query.refetch(),
  };
}
