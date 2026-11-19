/**
 * After sign-up or sign-in the answer is the new viewer: it goes straight into the viewer query,
 * so the navbar switches at once without asking again, and every other query is refetched
 * because what it showed was a visitor's view.
 */
import type { QueryClient } from "@tanstack/react-query";
import type { components } from "../../api/schema";
import { VIEWER_QUERY_KEY } from "../../app/shell";

export type ViewerOut = components["schemas"]["ViewerOut"];

/** Makes `viewerOut` the app's viewer and refreshes everything else. */
export async function switchToViewer(queryClient: QueryClient, viewerOut: ViewerOut): Promise<void> {
  queryClient.setQueryData(VIEWER_QUERY_KEY, viewerOut);
  await queryClient.invalidateQueries({ predicate: (query) => query.queryKey[0] !== VIEWER_QUERY_KEY[0] });
}
