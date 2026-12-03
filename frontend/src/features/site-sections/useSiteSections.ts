/** Which public sections show (`GET /api/site/sections`): the menu order and a visibility check for everything that links to a section. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import { PUBLIC_SECTIONS, type PublicSection } from "../../app/shell/sitePaths";
import type { SectionKey } from "./sectionKey";

export type { SectionKey };

/** The six menu sections in default order, used when the call fails (the API is down anyway). */
export const DEFAULT_MENU: readonly PublicSection[] = PUBLIC_SECTIONS;

export const SECTIONS_KEY = ["site-sections"] as const;

export interface SiteSections {
  /** False until the first answer (or failure) arrived. */
  ready: boolean;
  /** Visible menu sections in order; empty while loading so no link flashes. */
  menu: readonly PublicSection[];
  /** Whether a section is shown to the public; true while loading and on error. */
  isVisible: (key: SectionKey) => boolean;
}

/** The shared sections query; refreshed every 30 s and on focus. */
export function useSiteSections(): SiteSections {
  const query = useQuery({
    queryKey: SECTIONS_KEY,
    queryFn: () => ok(api.GET("/api/site/sections")),
    staleTime: 30_000,
    refetchOnWindowFocus: true,
  });
  if (query.isPending) return { ready: false, menu: [], isVisible: () => true };
  if (query.isError) return { ready: true, menu: DEFAULT_MENU, isVisible: () => true };
  const hidden = new Set(query.data.items.filter((item) => !item.visible).map((item) => item.key));
  return { ready: true, menu: query.data.nav.filter(isMenuKey), isVisible: (key) => !hidden.has(key) };
}

/** The API's `nav` holds menu sections only; this narrows the type for the links. */
function isMenuKey(key: SectionKey): key is PublicSection {
  return key !== "community";
}
