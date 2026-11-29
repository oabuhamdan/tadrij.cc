/** The schedule form's values and their conversion to and from the API's bodies (pure, no React). */
import type {
  ChangeBody,
  Level,
  OwnerSession,
  ScheduleBody,
} from "./useOwnerLive";

export type Platform = OwnerSession["platform"];
export type FormField =
  "title" | "option" | "date" | "time" | "duration" | "joinUrl";

export interface FormValues {
  title: string;
  /** "" (path-wide), "<topic>" (whole topic) or "<topic>:<level>". */
  option: string;
  date: string;
  time: string;
  duration: string;
  platform: Platform;
  joinUrl: string;
}

/** design note O05: durations offered; the API accepts 5..480 minutes. */
export const DURATIONS = [30, 45, 60, 90, 120] as const;
export const PLATFORMS: readonly Platform[] = ["zoom", "teams"];
const DEFAULT_DURATION = "60";

/** A blank form with the default duration and platform. */
export function emptyForm(): FormValues {
  return {
    title: "",
    option: "",
    date: "",
    time: "",
    duration: DEFAULT_DURATION,
    platform: "zoom",
    joinUrl: "",
  };
}

/** The select value for a topic and level. */
export function optionValue(topic: string | null, level: Level | null): string {
  if (topic === null) return "";
  return level === null ? topic : `${topic}:${level}`;
}

function parseOption(option: string): {
  topic: string | null;
  level: Level | null;
} {
  if (option === "") return { topic: null, level: null };
  const [topic = "", level] = option.split(":");
  return { topic, level: level ? (level as Level) : null };
}

/** The form of an existing session, for the edit dialog. Both languages store the same title, so the viewer's language one is used. */
export function formFromSession(
  session: OwnerSession,
  lang: "ar" | "en",
): FormValues {
  return {
    title: session.title[lang],
    option: optionValue(session.topic?.slug ?? null, session.level),
    date: session.date,
    time: session.time,
    duration: String(session.duration_minutes),
    platform: session.platform,
    joinUrl: session.join_url,
  };
}

/** Fields the owner has not filled in; the form shows "required" on them without a request. */
export function missingFields(values: FormValues): FormField[] {
  const required: FormField[] = ["title", "date", "time", "joinUrl"];
  return required.filter((field) => values[field].trim() === "");
}

/** The request body to schedule a session. */
export function scheduleBody(values: FormValues): ScheduleBody {
  const { topic, level } = parseOption(values.option);
  return {
    title: values.title.trim(),
    ...(topic ? { topic } : {}),
    ...(level ? { level } : {}),
    date: values.date,
    time: values.time,
    duration_minutes: Number(values.duration),
    platform: values.platform,
    join_url: values.joinUrl.trim(),
  };
}

/**
 * Only what changed since `initial`, so an unchanged start is not re-checked against "now" (a session
 * that has begun can still be edited); null when nothing changed. Topic and level go together.
 */
export function changeBody(
  values: FormValues,
  initial: FormValues,
): ChangeBody | null {
  const full = scheduleBody(values);
  const body: ChangeBody = {};
  if (values.title !== initial.title) body.title = full.title;
  if (values.option !== initial.option) {
    const { topic, level } = parseOption(values.option);
    body.topic = topic;
    body.level = level;
  }
  if (values.date !== initial.date) body.date = full.date;
  if (values.time !== initial.time) body.time = full.time;
  if (values.duration !== initial.duration)
    body.duration_minutes = full.duration_minutes;
  if (values.platform !== initial.platform) body.platform = full.platform;
  if (values.joinUrl !== initial.joinUrl) body.join_url = full.join_url;
  return Object.keys(body).length === 0 ? null : body;
}
