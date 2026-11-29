/** True under 860 px, where the editor's side menu stacks above the content and the map becomes a list (design O03). */
import { useSyncExternalStore } from "react";

const QUERY = "(max-width: 859px)";

function subscribe(onChange: () => void): () => void {
  const media = window.matchMedia(QUERY);
  media.addEventListener("change", onChange);
  return () => {
    media.removeEventListener("change", onChange);
  };
}

export function useNarrowEditor(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(QUERY).matches,
    () => false,
  );
}
