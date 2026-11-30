/** Writes to the admin fields: add, rename, reorder and delete. Each refreshes the list and the path cards that show field names. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { FIELDS_KEY, type AdminField, type FieldName } from "./useAdminFields";

/** Field names appear on the admin path cards, so that list is refreshed too (the key is admin-paths' own). */
function useRefresh() {
  const client = useQueryClient();
  return async () => {
    await client.invalidateQueries({ queryKey: FIELDS_KEY, exact: true });
    void client.invalidateQueries({ queryKey: ["admin-paths"] });
    void client.invalidateQueries({ queryKey: ["fields"] });
  };
}

/** `POST /api/admin/fields`: the slug and the last position come from the server. */
export function useAddField() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (name: FieldName) => ok(api.POST("/api/admin/fields", { body: { name } })),
    onSuccess: refresh,
  });
}

/** `PATCH /api/admin/fields/{slug}` with a new name. */
export function useRenameField() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ slug, name }: { slug: string; name: FieldName }) =>
      ok(api.PATCH("/api/admin/fields/{slug}", { params: { path: { slug } }, body: { name } })),
    onSuccess: refresh,
  });
}

/** `DELETE /api/admin/fields/{slug}`; a field in use answers 409 `field_in_use` and nothing changes. */
export function useDeleteField() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: async (slug: string) => {
      await api.DELETE("/api/admin/fields/{slug}", { params: { path: { slug } } });
    },
    onSuccess: refresh,
  });
}

/** Saves a new order: the rows whose position changed get their new one, one request each. */
export function useReorderFields() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: async (ordered: AdminField[]) => {
      for (const [index, row] of ordered.entries()) {
        const position = index + 1;
        if (row.display_order === position) continue;
        await ok(api.PATCH("/api/admin/fields/{slug}", { params: { path: { slug: row.slug } }, body: { display_order: position } }));
      }
    },
    onSettled: refresh,
  });
}
