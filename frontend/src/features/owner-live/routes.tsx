/** The owner's live sessions route (O05), `/owner/live`; the page loads lazily and only while Live shows (ADR 0015). */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [
  gatedRoute("owner/live", "live", async () => (await import("./OwnerLivePage")).OwnerLivePage),
];
