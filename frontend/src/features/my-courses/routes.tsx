/** The student's course list `/my/courses`; the page loads lazily and only while Courses shows (ADR 0015). */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("my/courses", "courses", async () => (await import("./MyCoursesPage")).MyCoursesPage),
];
