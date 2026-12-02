/** The shapes the progress card screens read, taken from the generated API types. */
import type { components } from "../../api/schema";

/** What the learner's share control shows (`GET/PUT /api/me/paths/{slug}/share`). */
export type ShareState = components["schemas"]["ShareState"];

/** A card as a visitor sees it (`GET /api/progress-cards/{token}`). */
export type PublicCard = components["schemas"]["PublicCard"];
