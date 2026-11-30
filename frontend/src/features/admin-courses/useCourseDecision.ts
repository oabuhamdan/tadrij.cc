/** Approve a course or send it back with a note; the answer replaces the cached row and moves the counts. */
import { useMutation, useQueryClient, type InfiniteData } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { applyDecision } from "./applyDecision";
import { COURSES_KEY, type AdminCourse, type AdminCoursePage } from "./useAdminCourses";

export type Decision = { kind: "approve" } | { kind: "changes"; note: string };

function send(slug: string, decision: Decision): Promise<AdminCourse> {
  const params = { params: { path: { slug } } };
  if (decision.kind === "approve") return ok(api.POST("/api/admin/courses/{slug}/approve", params));
  return ok(api.POST("/api/admin/courses/{slug}/request-changes", { ...params, body: { note: decision.note } }));
}

/** One mutation for both decisions; the overview's "courses waiting" is refreshed too. */
export function useCourseDecision(slug: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (decision: Decision) => send(slug, decision),
    onSuccess: (updated) => {
      client.setQueryData<InfiniteData<AdminCoursePage>>(COURSES_KEY, (data) => (data ? applyDecision(data, updated) : data));
      void client.invalidateQueries({ queryKey: ["admin-overview"] });
    },
  });
}
