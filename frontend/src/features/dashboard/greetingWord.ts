/** The time-of-day word of the dashboard greeting (spec "S02 Dashboard"; ADR 0004 on the app clock). */

export type GreetingWord = "morning" | "afternoon" | "evening";

/** Morning before 12:00, afternoon before 18:00, evening after. */
export function greetingWord(hour: number): GreetingWord {
  if (hour < 12) return "morning";
  if (hour < 18) return "afternoon";
  return "evening";
}

/** The hour (0 to 23) of an instant in the viewer's zone. */
export function hourInZone(instant: Date, zone: string): number {
  const hour = new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    hourCycle: "h23",
    timeZone: zone,
  }).format(instant);
  return Number(hour);
}
