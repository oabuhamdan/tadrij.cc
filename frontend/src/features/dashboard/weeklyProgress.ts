/** Whole hours learned and hours left of the goal (design note S02: filled blocks are whole learned hours). */
export function weeklyProgress(learnedMinutes: number, goalHours: number): { learned: number; left: number } {
  const learned = Math.min(Math.floor(learnedMinutes / 60), goalHours);
  return { learned, left: goalHours - learned };
}
