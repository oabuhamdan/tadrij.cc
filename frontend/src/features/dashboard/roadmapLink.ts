/** Addresses the dashboard opens: the student's roadmap page (`/my/roadmap?path=&topic=`, a fork's panel) or a topic's page at a level (ADR 0014). */
import { topicPath } from "../topic-page/topicPath";

export function roadmapLink(path: string, topic?: string, level?: string | null): string {
  if (topic && level) return topicPath(path, topic, level);
  const params = new URLSearchParams({ path });
  if (topic) params.set("topic", topic);
  return `/my/roadmap?${params.toString()}`;
}
