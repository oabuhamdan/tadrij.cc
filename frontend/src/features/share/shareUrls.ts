/**
 * Pure builders of the addresses the Share action hands out (roadmap item 23, feature `share-previews`).
 * Every shared address starts from `public_base_url` (ADR 0011), never from `window.location`, and
 * carries `utm_source=<channel>&utm_medium=share` so shares are measurable.
 */
import type { Language } from "../../i18n/language";
import { twinPath } from "../seo/languagePrefix";

/** Where a shared address goes: a plain link channel, the clipboard or the device's own share sheet. */
export type ShareChannel = "whatsapp" | "x" | "linkedin" | "copy" | "native";

/** The channels that open a third-party page by a plain link. */
export type LinkChannel = Extract<ShareChannel, "whatsapp" | "x" | "linkedin">;

export const LINK_CHANNELS: readonly LinkChannel[] = ["whatsapp", "x", "linkedin"];

/** The address of the page `pathname` (router-relative, no language prefix) in `lang`, on the public origin. */
export function canonicalShareAddress(publicBaseUrl: string, pathname: string, lang: Language): string {
  return `${publicBaseUrl.replace(/\/+$/, "")}${twinPath(pathname, lang)}`;
}

/** `address` with the campaign tag of `channel` added (an existing query is kept). */
export function taggedAddress(address: string, channel: ShareChannel): string {
  const url = new URL(address);
  url.searchParams.set("utm_source", channel);
  url.searchParams.set("utm_medium", "share");
  return url.toString();
}

const INTENT_BASE: Record<LinkChannel, string> = {
  whatsapp: "https://wa.me/",
  x: "https://twitter.com/intent/tweet",
  linkedin: "https://www.linkedin.com/sharing/share-offsite/",
};

function query(params: Record<string, string>): string {
  return Object.entries(params)
    .map(([key, value]) => `${key}=${encodeURIComponent(value)}`)
    .join("&");
}

interface ShareLinkInput {
  /** The canonical address of the page, untagged. */
  address: string;
  /** The sentence that goes with it. */
  text: string;
  channel: LinkChannel;
}

/** The plain link that opens `channel`'s own share page with the tagged address and the text filled in. */
export function shareLink({ address, text, channel }: ShareLinkInput): string {
  const url = taggedAddress(address, channel);
  const base = INTENT_BASE[channel];
  if (channel === "whatsapp") return `${base}?${query({ text: `${text} ${url}` })}`;
  if (channel === "x") return `${base}?${query({ url, text })}`;
  return `${base}?${query({ url })}`;
}
