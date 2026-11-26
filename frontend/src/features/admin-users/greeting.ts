/** The overview's greeting (A01): "Good morning/evening, <first name>" from the app clock's hour. */

export type GreetingPart = "morning" | "evening";

/** Morning until 11:59, evening from noon (the design has only these two greetings). */
export function greetingPart(hour: number): GreetingPart {
  return hour < 12 ? "morning" : "evening";
}

/** The hour (0 to 23) of `instant` in `zone`. */
export function hourInZone(instant: Date, zone: string): number {
  const parts = new Intl.DateTimeFormat("en", { hour: "numeric", hourCycle: "h23", timeZone: zone }).formatToParts(instant);
  const hour = parts.find((part) => part.type === "hour")?.value ?? "0";
  return Number(hour) % 24;
}

/** The first word of a display name ("Muna Omari" gives "Muna"); the whole name when it has one word. */
export function firstName(displayName: string): string {
  return displayName.trim().split(/\s+/)[0] ?? "";
}
