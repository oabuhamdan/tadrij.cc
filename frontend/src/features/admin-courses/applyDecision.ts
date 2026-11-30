/** Puts an approved or sent-back course into the cached pages and moves the status counts with it. */
import type { InfiniteData } from "@tanstack/react-query";
import type { AdminCourse, AdminCoursePage } from "./useAdminCourses";

/** Replaces the row by `updated` (same slug) in every page and shifts one count from its old status to the new one. */
export function applyDecision(data: InfiniteData<AdminCoursePage>, updated: AdminCourse): InfiniteData<AdminCoursePage> {
  const before = data.pages.flatMap((page) => page.items).find((item) => item.slug === updated.slug);
  if (!before || before.status === updated.status) return data;
  return {
    ...data,
    pages: data.pages.map((page) => ({
      ...page,
      items: page.items.map((item) => (item.slug === updated.slug ? updated : item)),
      counts: {
        ...page.counts,
        [before.status]: page.counts[before.status] - 1,
        [updated.status]: page.counts[updated.status] + 1,
      },
    })),
  };
}
