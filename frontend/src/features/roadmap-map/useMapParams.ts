/**
 * What the address remembers on the map page: the try-out depth (`?depth=`), Map or List
 * (`?view=`) and the selected topic (`?topic=`) with its level tab (`?level=`). Depth and view replace the history entry;
 * selecting a topic pushes one, so Back closes the panel (spec: "Implementation Decisions").
 */
import { useSearchParams } from "react-router";
import type { Depth } from "../../design-system";
import { parseDepth } from "../roadmaps/depthParam";
import { parseLevel } from "./levelChoice";

export type MapView = "map" | "list";

export interface MapParams {
  depth: Depth;
  view: MapView;
  /** The selected topic's slug as typed in the address; the page checks it names a node. */
  topic: string | null;
  setDepth: (depth: Depth) => void;
  setView: (view: MapView) => void;
  selectTopic: (slug: string) => void;
  /** Selects a topic with one of its level tabs open (one history entry). */
  openLevel: (slug: string, level: Depth) => void;
  /** Clears the selection and its level without adding a history entry. */
  closeTopic: () => void;
  /** The level tab asked for in the address (`?level=`), or null for "the try-out depth". */
  level: Depth | null;
  setLevel: (level: Depth) => void;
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
    view: params.get("view") === "list" ? "list" : "map",
    topic: params.get("topic"),
    setDepth: (depth) => {
      change((next) => next.set("depth", depth), true);
    },
    setView: (view) => {
      change(
        (next) =>
          view === "list" ? next.set("view", "list") : next.delete("view"),
        true,
      );
    },
    selectTopic: (slug) => {
      change((next) => {
        next.set("topic", slug);
        next.delete("level");
      }, false);
    },
    openLevel: (slug, level) => {
      change((next) => {
        next.set("topic", slug);
        next.set("level", level);
      }, false);
    },
    closeTopic: () => {
      change((next) => {
        next.delete("topic");
        next.delete("level");
      }, true);
    },
    level: parseLevel(params.get("level")),
    setLevel: (level) => {
      change((next) => next.set("level", level), true);
    },
  };
}
