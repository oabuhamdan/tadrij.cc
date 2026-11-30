import { describe, expect, it } from "vitest";
import { applyDecision } from "./applyDecision";
import type { AdminCourse, AdminCoursePage } from "./useAdminCourses";

const course = (slug: string, status: AdminCourse["status"]): AdminCourse => ({
  slug,
  status,
  title: { ar: slug, en: slug },
  trainer: { slug: "t", name: { ar: "t", en: "t" } },
  lesson_count: 3,
  topic: null,
  review_note: null,
  updated_at: "2026-11-30T00:00:00Z",
});

const page: AdminCoursePage = {
  items: [course("a", "in_review"), course("b", "published")],
  total: 2,
  limit: 20,
  offset: 0,
  counts: { in_review: 1, published: 1, draft: 0 },
};

describe("applyDecision", () => {
  it("replaces the row and moves the count", () => {
    const next = applyDecision({ pages: [page], pageParams: [0] }, course("a", "published"));
    expect(next.pages[0]?.items[0]?.status).toBe("published");
    expect(next.pages[0]?.counts).toEqual({ in_review: 0, published: 2, draft: 0 });
  });

  it("moves a sent-back course to draft", () => {
    const next = applyDecision({ pages: [page], pageParams: [0] }, course("a", "draft"));
    expect(next.pages[0]?.counts).toEqual({ in_review: 0, published: 1, draft: 1 });
  });

  it("leaves unknown rows alone", () => {
    const data = { pages: [page], pageParams: [0] };
    expect(applyDecision(data, course("zzz", "published"))).toBe(data);
  });
});
