/** Everything the page needs, folded into one state: which path, its map, and the student's progress on it. */
import { useCurrentPath } from "./useCurrentPath";
import { useProgress } from "./useProgress";
import { isPathNotFound, useRoadmapMap } from "../roadmap-map/useRoadmapMap";
import type { PathMapData } from "../roadmap-map/mapTypes";
import type { ProgressData } from "./types";

export type MyRoadmapState =
  | { status: "loading" }
  | { status: "error"; retry: () => void }
  | { status: "empty" }
  | { status: "ready"; path: PathMapData; progress: ProgressData };

/** `enabled` is false until the viewer is known to be a student (the panel guard shows otherwise). */
export function useMyRoadmap(enabled: boolean): MyRoadmapState {
  const current = useCurrentPath(enabled);
  const slug = current.slug ?? "";
  const hasPath = current.slug !== null;
  const map = useRoadmapMap(slug, enabled && hasPath);
  const progress = useProgress(slug, enabled && hasPath && map.isSuccess);

  if (current.isError) return { status: "error", retry: current.retry };
  if (current.isPending) return { status: "loading" };
  if (!hasPath) return { status: "empty" };
  if (map.isError) {
    if (isPathNotFound(map.error)) return { status: "empty" };
    return { status: "error", retry: () => void map.refetch() };
  }
  if (progress.isError) {
    if (isPathNotFound(progress.error)) return { status: "empty" };
    return { status: "error", retry: () => void progress.refetch() };
  }
  if (!map.data || !progress.data) return { status: "loading" };
  return { status: "ready", path: map.data, progress: progress.data };
}
