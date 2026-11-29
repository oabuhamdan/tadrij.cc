/**
 * Sign out (item 3 `auth`; SiteHeader's avatar menu "Sign out", M01): ends the session on the
 * server, then goes Home, makes the viewer a visitor and drops every other cached answer, so the
 * next person on this computer sees nothing of the last one. A failure leaves the person signed
 * in and says so in a toast.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { api, ok } from "../../api/client";
import { useToast } from "../../design-system";
import { HOME_PATH } from "./sitePaths";
import { VIEWER_QUERY_KEY } from "./viewer";

/** `signOut()` and whether it is under way. */
export function useSignOut(): { signOut: () => void; isPending: boolean } {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const toast = useToast();
  const mutation = useMutation({
    mutationFn: () => ok(api.POST("/api/auth/sign-out")),
    onSuccess: async () => {
      // Home first, so a panel page never flashes its "sign in" guard on the way out.
      await navigate(HOME_PATH);
      queryClient.setQueryData(VIEWER_QUERY_KEY, { viewer: null });
      // Let the page that is leaving unmount and the panel queries (enabled only for a student) switch
      // off, or they would refetch as a visitor and log a 401.
      await new Promise((resolve) => setTimeout(resolve, 0));
      // Reset (not only remove) so queries still on screen refetch as a visitor's.
      await queryClient.resetQueries({ predicate: (query) => query.queryKey[0] !== VIEWER_QUERY_KEY[0] });
    },
    onError: () => {
      toast.show({ message: t("app:account.signOutFailed") });
    },
  });
  return {
    signOut: () => {
      if (!mutation.isPending) mutation.mutate();
    },
    isPending: mutation.isPending,
  };
}
