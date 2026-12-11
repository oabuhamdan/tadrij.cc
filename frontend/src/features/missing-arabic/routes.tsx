/** `/missing-arabic`: the public list of English-only resources, behind the section switch (feature `missing-arabic`). */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("missing-arabic", "missing-arabic", async () => (await import("./MissingArabicPage")).MissingArabicPage),
];
