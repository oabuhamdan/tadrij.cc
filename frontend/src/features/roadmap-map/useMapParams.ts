/**
 * What the address remembers on the map page: the try-out depth (`?depth=`), Map or List
 * (`?view=`) and the selected topic (`?topic=`). `?level=` belongs to the topic page and is ignored here. Depth and view replace the history entry;
 * selecting a topic pushes one, so Back closes the panel (spec: "Implementation Decisions").
 */
import { useSearchParams } from "react-router";
import type { Depth } from "../../design-system";
import { parseDepth } from "../roadmaps/depthParam";

export type MapView = "map" | "list" | "missing";

export interface MapParams {
  depth: Depth;
  view: MapView;
  /** The selected topic's slug as typed in the address; the page checks it names a node. */
  topic: string | null;
  setDepth: (depth: Depth) => void;
  setView: (view: MapView) => void;
  selectTopic: (slug: string) => void;
  /** Clears the selection without adding a history entry. */
  closeTopic: () => void;
}

/** `?view=list` and `?view=missing` are known; anything else is the map. */
function parseView(value: string | null): MapView {
  return value === "list" || value === "missing" ? value : "map";
}

export function useMapParams(): MapParams {
  const [params, setParams] = useSearchParams();
  const change = (edit: (next: URLSearchParams) => void, replace: boolean) => {
    const next = new URLSearchParams(params);
    edit(next);
    setParams(next, { replace });
  };
  return {
    depth: parseDepth(params.get("depth")),
    view: parseView(params.get("view")),
    topic: params.get("topic"),
    setDepth: (depth) => {
      change((next) => next.set("depth", depth), true);
    },
    setView: (view) => {
      change(
        (next) =>
          view === "map" ? next.delete("view") : next.set("view", view),
        true,
      );
    },
    selectTopic: (slug) => {
      change((next) => next.set("topic", slug), false);
    },
    closeTopic: () => {
      change((next) => next.delete("topic"), true);
    },
  };
}
