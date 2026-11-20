/** The roadmaps that have published courses (`GET /api/courses/paths`), for the filter pills. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";

export function useCoursePaths() {
  return useQuery({
    queryKey: ["courses", "paths"],
    queryFn: () => ok(api.GET("/api/courses/paths")),
  });
}
