/** Saves one account's trainer and admin roles (`PUT /api/admin/users/{id}/roles`) and refreshes the directory. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ApiError } from "../../api/ApiError";
import { api, ok } from "../../api/client";
import type { RoleChoice } from "./roleEdit";

/** On success or a vanished account the cached lists (rows and pill counts) are fetched again. */
export function useSetRoles(accountId: number) {
  const queryClient = useQueryClient();
  const refresh = () =>
    queryClient.invalidateQueries({ queryKey: ["admin-users"] });
  return useMutation({
    mutationFn: (choice: RoleChoice) =>
      ok(
        api.PUT("/api/admin/users/{account_id}/roles", {
          params: { path: { account_id: accountId } },
          body: choice,
        }),
      ),
    onSuccess: refresh,
    onError: (error) => {
      if (error instanceof ApiError && error.code === "user_not_found")
        void refresh();
    },
  });
}
