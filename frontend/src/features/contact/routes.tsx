/** `/contact`: the Contact Us page (P11); not-found while the section is hidden. */
import type { RouteObject } from "react-router";
import { gatedRoute } from "../site-sections/gatedRoute";

export const routes: RouteObject[] = [gatedRoute("contact", "contact", async () => (await import("./ContactPage")).ContactPage)];
