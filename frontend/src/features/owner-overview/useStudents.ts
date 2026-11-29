/** The students of one path (`GET /api/owner/paths/{slug}/students`) and one student's panel data. */
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";

export type StudentRow = components["schemas"]["OwnerStudentRow"];
export type StudentDetail = components["schemas"]["OwnerStudentDetail"];
export type StudentPage = components["schemas"]["OwnerStudentPage"];
export type StudentCounts = StudentPage["counts"];
export type StudentGroup = "risk" | "active" | "new" | "all";

/** Tile order of O02. */
export const STUDENT_GROUPS: readonly StudentGroup[] = ["risk", "active", "new", "all"];
export const PAGE_SIZE = 20;

export interface StudentsQuery {
  group: StudentGroup;
  q: string;
  /** 1-based page number. */
  page: number;
}

export function useStudents(slug: string, { group, q, page }: StudentsQuery) {
  return useQuery({
    queryKey: ["owner-students", slug, group, q, page],
    placeholderData: keepPreviousData,
    queryFn: () =>
      ok(
        api.GET("/api/owner/paths/{slug}/students", {
          params: { path: { slug }, query: { group, q: q || undefined, limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE } },
        }),
      ),
  });
}

/** One student's panel; `id` null means nothing to load. A 404 (another path's student, a bad id) is an error with status 404. */
export function useStudent(slug: string, id: number | null) {
  return useQuery({
    queryKey: ["owner-student", slug, id],
    enabled: id !== null,
    retry: false,
    queryFn: () => ok(api.GET("/api/owner/paths/{slug}/students/{student_id}", { params: { path: { slug, student_id: id ?? 0 } } })),
  });
}
