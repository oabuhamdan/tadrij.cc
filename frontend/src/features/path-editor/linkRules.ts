/** Client-side rules of one path link, mirroring the server's (`links_service.py`): a row failing them is shown with its error and never sent. */
import type { components } from "../../api/schema";

export type LinkKind = components["schemas"]["PathLinkEdit"]["kind"];

export const LINK_KINDS: readonly LinkKind[] = [
  "discord",
  "telegram",
  "whatsapp",
  "github",
  "youtube",
  "link",
];
export const MAX_LINKS = 10;
export const MAX_LABEL_LENGTH = 80;
const MAX_URL_LENGTH = 2048;

// design note: the kind select of O03. Kind `link` is absent on purpose: it accepts any https host.
const HOSTS_BY_KIND: Partial<Record<LinkKind, readonly string[]>> = {
  discord: ["discord.gg", "discord.com", "www.discord.com"],
  telegram: ["t.me", "telegram.me", "telegram.org"],
  whatsapp: ["wa.me", "chat.whatsapp.com", "api.whatsapp.com", "whatsapp.com"],
  github: ["github.com", "www.github.com"],
  youtube: ["youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"],
};

export interface LinkDraft {
  kind: LinkKind;
  label: { ar: string; en: string };
  url: string;
}

export type LinkErrorCode =
  "required" | "too_long" | "invalid_url" | "link_host_mismatch";

export interface LinkErrors {
  labelAr?: LinkErrorCode;
  labelEn?: LinkErrorCode;
  url?: LinkErrorCode;
}

/** Whitespace and control characters are never valid inside a URL. */
function hasBlankOrControl(text: string): boolean {
  return [...text].some(
    (char) =>
      /\s/.test(char) || char.charCodeAt(0) < 32 || char.charCodeAt(0) === 127,
  );
}

const HOST_NAME =
  /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/;

/** The lower-case host of an acceptable https URL (no user-info, no IP address, at least two labels), or null. */
function httpsHost(raw: string): string | null {
  const candidate = raw.trim();
  if (
    candidate.length === 0 ||
    candidate.length > MAX_URL_LENGTH ||
    hasBlankOrControl(candidate)
  )
    return null;
  let parsed: URL;
  try {
    parsed = new URL(candidate);
  } catch {
    return null;
  }
  if (
    parsed.protocol !== "https:" ||
    parsed.username !== "" ||
    parsed.password !== ""
  )
    return null;
  const host = parsed.hostname.toLowerCase();
  const labels = host.split(".");
  const lastLabel = labels[labels.length - 1] ?? "";
  if (!HOST_NAME.test(host) || /^\d+$/.test(lastLabel)) return null;
  return host;
}

function labelError(value: string): LinkErrorCode | undefined {
  const length = value.trim().length;
  if (length === 0) return "required";
  return length > MAX_LABEL_LENGTH ? "too_long" : undefined;
}

function urlError(kind: LinkKind, raw: string): LinkErrorCode | undefined {
  const host = httpsHost(raw);
  if (host === null) return "invalid_url";
  const hosts = HOSTS_BY_KIND[kind];
  return hosts && !hosts.includes(host) ? "link_host_mismatch" : undefined;
}

/** The errors of one row; an empty object means the row can be sent. */
export function validateLink(link: LinkDraft): LinkErrors {
  const errors: LinkErrors = {};
  const labelAr = labelError(link.label.ar);
  const labelEn = labelError(link.label.en);
  const url = urlError(link.kind, link.url);
  if (labelAr) errors.labelAr = labelAr;
  if (labelEn) errors.labelEn = labelEn;
  if (url) errors.url = url;
  return errors;
}

export function hasErrors(errors: LinkErrors): boolean {
  return Object.keys(errors).length > 0;
}

/** Server `fields` (`links.2.url`, `links.0.label.ar`) as errors per row index. */
export function serverErrorsByRow(
  fields: Readonly<Record<string, string>>,
): Map<number, LinkErrors> {
  const rows = new Map<number, LinkErrors>();
  for (const [name, reason] of Object.entries(fields)) {
    const match = /^links\.(\d+)\.(url|label\.ar|label\.en)$/.exec(name);
    if (!match) continue;
    const index = Number(match[1]);
    const code = toCode(reason);
    const errors = rows.get(index) ?? {};
    if (match[2] === "url") errors.url = code;
    else if (match[2] === "label.ar") errors.labelAr = code;
    else errors.labelEn = code;
    rows.set(index, errors);
  }
  return rows;
}

function toCode(reason: string): LinkErrorCode {
  if (
    reason === "link_host_mismatch" ||
    reason === "invalid_url" ||
    reason === "too_long"
  )
    return reason;
  return reason.includes("short") || reason === "required"
    ? "required"
    : "invalid_url";
}
