/**
 * Writes the page's head tags after client-side navigation. The API's HTML marks the tags it
 * wrote with `data-seo`; these helpers update that element or create it once, so the head never
 * holds two canonicals or two descriptions (spec feature `public-html`).
 */

type Tag = "meta" | "link";

function find(seo: string): HTMLElement | null {
  return document.head.querySelector<HTMLElement>(`[data-seo="${seo}"]`);
}

/** Updates (or creates) the head element marked `data-seo=<seo>`, setting `attributes`. */
function upsert(tag: Tag, seo: string, attributes: Record<string, string>): void {
  const element = find(seo) ?? document.head.appendChild(document.createElement(tag));
  element.setAttribute("data-seo", seo);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
}

/** Removes the element marked `data-seo=<seo>`, if any. */
function remove(seo: string): void {
  find(seo)?.remove();
}

export function setTitle(title: string): void {
  document.title = title;
  const element = find("title");
  if (element) element.textContent = title;
}

export function setDescription(description: string): void {
  upsert("meta", "description", { name: "description", content: description });
}

/** `noindex` adds the robots tag; otherwise it is removed so the page can be indexed. */
export function setRobots(noindex: boolean): void {
  if (noindex) upsert("meta", "robots", { name: "robots", content: "noindex" });
  else remove("robots");
}

export interface Addresses {
  /** This page's own address (its canonical). */
  own: string;
  ar: string;
  en: string;
}

/** Points canonical, hreflang `ar`, `en` and `x-default` at the page's addresses. */
export function setAddresses(addresses: Addresses): void {
  upsert("link", "canonical", { rel: "canonical", href: addresses.own });
  upsert("link", "alternate-ar", { rel: "alternate", hreflang: "ar", href: addresses.ar });
  upsert("link", "alternate-en", { rel: "alternate", hreflang: "en", href: addresses.en });
  upsert("link", "alternate-default", { rel: "alternate", hreflang: "x-default", href: addresses.ar });
}

/** Removes canonical and hreflang links (a page that must not be indexed names no address). */
export function clearAddresses(): void {
  for (const seo of ["canonical", "alternate-ar", "alternate-en", "alternate-default"]) remove(seo);
}
