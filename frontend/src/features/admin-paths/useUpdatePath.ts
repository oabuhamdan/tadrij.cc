/** Saves the changed fields of one path (`PATCH /api/admin/paths/{slug}`) and puts the answer into the cached list. */
import { useMutation, useQueryClient, type InfiniteData } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { PATHS_KEY, type AdminPath } from "./useAdminPaths";

export type PathChanges = components["schemas"]["AdminPathUpdateForm"];
type PathsPage = components["schemas"]["Page_AdminPathRow_"];

function replaceRow(data: InfiniteData<PathsPage> | undefined, row: AdminPath): InfiniteData<PathsPage> | undefined {
  if (!data) return data;
  return { ...data, pages: data.pages.map((page) => ({ ...page, items: page.items.map((item) => (item.slug === row.slug ? row : item)) })) };
}

/** The overview and the owner panel's path list depend on owners and status, so they are refreshed too. */
export function useUpdatePath(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (changes: PathChanges) =>
      ok(api.PATCH("/api/admin/paths/{slug}", { params: { path: { slug } }, body: changes })),
    onSuccess: (row) => {
      client.setQueryData<InfiniteData<PathsPage>>(PATHS_KEY, (data) => replaceRow(data, row));
      void client.invalidateQueries({ queryKey: PATHS_KEY, exact: true });
      void client.invalidateQueries({ queryKey: ["admin-overview"] });
      void client.invalidateQueries({ queryKey: ["owner-paths"] });
    },
  });
}
