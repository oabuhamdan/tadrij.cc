/**
 * Saves the target depth (`PUT /api/me/paths/{slug}/target`). The switch moves at once (the cached
 * progress is edited), the server's answer then recomputes percent and Continue, and a failure
 * puts the old value back and shows the error toast. Rings never depend on the target.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, ok } from "../../api/client";
import { useToast, type Depth } from "../../design-system";
import { progressKey } from "./useProgress";
import type { ProgressData } from "./types";

export function useSaveTarget(slug: string) {
  const queryClient = useQueryClient();
  const toast = useToast();
  const { t } = useTranslation();
  const key = progressKey(slug);

  return useMutation({
    mutationFn: (depth: Depth) =>
      ok(
        api.PUT("/api/me/paths/{slug}/target", {
          params: { path: { slug } },
          body: { depth },
        }),
      ),
    onMutate: async (depth) => {
      await queryClient.cancelQueries({ queryKey: key });
      const before = queryClient.getQueryData<ProgressData>(key);
      if (before) {
        queryClient.setQueryData<ProgressData>(key, {
          ...before,
          target: depth,
          effective_target: depth,
        });
      }
      return { before };
    },
    onError: (_error, _depth, context) => {
      if (context?.before) queryClient.setQueryData(key, context.before);
      toast.show({ message: t("my-roadmap:target.saveFailed") });
    },
    onSuccess: (_saved, depth) => {
      toast.show({
        message: t("my-roadmap:target.changed", {
          depth: t(`design-system:depth.${depth}`),
        }),
      });
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: key }),
  });
}
