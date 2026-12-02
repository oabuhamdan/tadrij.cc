/**
 * The learner's share control for one path: the state (`GET /api/me/paths/{slug}/share`) and the
 * two writes. Both move the switch at once and put the old state back, with the localized error
 * message, when the server refuses (design: optimistic updates roll back).
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, ok } from "../../api/client";
import { ApiError, errorKey } from "../../api/ApiError";
import { useToast } from "../../design-system";
import type { ShareState } from "./types";

const shareKey = (slug: string) => ["progress-share", slug] as const;

/** The server refuses a card before the first completed level with this code. */
export function isNothingToShare(error: unknown): boolean {
  return error instanceof ApiError && error.status === 409 && error.code === "nothing_to_share";
}

export function useShareState(slug: string) {
  return useQuery({
    queryKey: shareKey(slug),
    queryFn: () => ok(api.GET("/api/me/paths/{slug}/share", { params: { path: { slug } } })),
  });
}

/** Turns the card on or off; `enable` and `disable` are the two actions the switch calls. */
export function useShareToggle(slug: string) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const { t } = useTranslation();
  const key = shareKey(slug);

  const write = useMutation({
    mutationFn: async (on: boolean): Promise<ShareState | undefined> => {
      if (on) return ok(api.PUT("/api/me/paths/{slug}/share", { params: { path: { slug } } }));
      await api.DELETE("/api/me/paths/{slug}/share", { params: { path: { slug } } });
      return undefined;
    },
    onMutate: async (on) => {
      await queryClient.cancelQueries({ queryKey: key });
      const before = queryClient.getQueryData<ShareState>(key);
      if (before) queryClient.setQueryData<ShareState>(key, { ...before, enabled: on, url: on ? before.url : null });
      return { before };
    },
    onError: (error, _on, context) => {
      if (context?.before) queryClient.setQueryData(key, context.before);
      toast.show({ message: t(isNothingToShare(error) ? "progress-card:panel.needsLevel" : errorKey(error)) });
    },
    onSuccess: (state) => {
      if (state) queryClient.setQueryData(key, state);
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: key }),
  });

  return {
    enable: () => {
      write.mutate(true);
    },
    disable: () => {
      write.mutate(false);
    },
    pending: write.isPending,
    /** True after the server said there is nothing to share yet (no completed level). */
    refused: isNothingToShare(write.error),
  };
}
