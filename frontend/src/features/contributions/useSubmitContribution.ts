/** Sends a suggestion (`POST /api/paths/{slug}/topics/{topic}/contributions`) and refreshes the lists it can appear in. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type ContributionForm = components["schemas"]["ContributionIn"];

interface Submission {
  pathSlug: string;
  topicSlug: string;
  form: ContributionForm;
}

export function useSubmitContribution() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ pathSlug, topicSlug, form }: Submission) =>
      ok(
        api.POST("/api/paths/{slug}/topics/{topic_slug}/contributions", {
          params: { path: { slug: pathSlug, topic_slug: topicSlug } },
          body: form,
        }),
      ),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["my-contributions"] });
    },
  });
}
