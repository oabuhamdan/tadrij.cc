/** The editor overview of one owned path (`GET /api/owner/paths/{slug}/editor`); later features invalidate this key after each write so the header numbers stay true. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type EditorOverview = components["schemas"]["EditorOverview"];

export const pathEditorKey = (slug: string) => ["path-editor", slug] as const;

export function usePathEditor(slug: string) {
  return useQuery({
    queryKey: pathEditorKey(slug),
    queryFn: () => ok(api.GET("/api/owner/paths/{slug}/editor", { params: { path: { slug } } })),
  });
}
