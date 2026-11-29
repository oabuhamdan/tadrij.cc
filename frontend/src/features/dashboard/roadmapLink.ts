/** Addresses on the student's roadmap page that the dashboard opens (`/my/roadmap?path=&topic=&level=`). */
export function roadmapLink(path: string, topic?: string, level?: string | null): string {
  const params = new URLSearchParams({ path });
  if (topic) params.set("topic", topic);
  if (topic && level) params.set("level", level);
  return `/my/roadmap?${params.toString()}`;
}
