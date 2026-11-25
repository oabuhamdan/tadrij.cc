/** Upcoming sessions for a trainer (the aside on the trainer profile). */
import { useLiveSessions } from "./useLiveSessions";

export function useTrainerLives(slug: string) {
  return useLiveSessions({ when: "upcoming", trainer: slug, limit: 3 });
}
