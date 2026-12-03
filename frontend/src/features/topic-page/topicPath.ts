/** The address of a topic page (`/roadmaps/<path>/<topic>`), at a level when one is known; the one place that builds it (ADR 0014). */
import { roadmapPath } from "../../app/shell";

export function topicPath(
  pathSlug: string,
  topicSlug: string,
  level?: string | null,
): string {
  const base = `${roadmapPath(pathSlug)}/${encodeURIComponent(topicSlug)}`;
  return level ? `${base}?level=${level}` : base;
}
