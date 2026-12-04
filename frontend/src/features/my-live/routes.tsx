/** The student's live sessions `/my/live`; the page loads lazily and only while Live shows (ADR 0015). */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [gatedRoute("my/live", "live", async () => (await import("./MyLivePage")).MyLivePage)];
