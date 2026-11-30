/**
 * The viewer (CONTEXT.md): whoever is looking. `useViewer` asks `GET /api/viewer`; item 3
 * invalidates `VIEWER_QUERY_KEY` on sign-in and sign-out. A failed call counts as a visitor, so
 * the navbar never shows an error.
 */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type Viewer = components["schemas"]["Viewer"];
export type Panel = components["schemas"]["Panel"];

/** The panels in the order menus list them (design note `s_panels`). */
export const PANELS: readonly Panel[] = ["student", "owner", "admin"];

export const VIEWER_QUERY_KEY = ["viewer"] as const;

export interface ViewerState {
  /** "loading" only before the first answer; an error is "ready" with a visitor. */
  status: "loading" | "ready";
  viewer: Viewer | null;
}

/** Who is looking: `null` for a visitor (or when the API could not say). */
export function useViewer(): ViewerState {
  const query = useQuery({
    queryKey: VIEWER_QUERY_KEY,
    queryFn: () => ok(api.GET("/api/viewer")),
    staleTime: 60_000,
  });
  if (query.isPending) return { status: "loading", viewer: null };
  return { status: "ready", viewer: query.data?.viewer ?? null };
}

export { canEnterPanel, isAdminOutsideOwnerPanel } from "./panelAccess";
