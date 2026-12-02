/** The brand (name, tagline, mark) from `GET /api/site`, with a neutral fallback while it loads or fails. */
import { useQuery } from "@tanstack/react-query";
import { api, ok } from "../../api/client";
import type { components } from "../../api/schema";
import { useLanguage } from "../../i18n/useLanguage";

/** Shown where the brand would be until the API answers (or when it cannot). */
export const BRAND_FALLBACK = "…";

export type SiteInfo = components["schemas"]["SiteInfo"];

/** The shared site query: the footer, the brand and the page meta read the same cached answer. */
export function useSiteQuery() {
  return useQuery({
    queryKey: ["site"],
    queryFn: () => ok(api.GET("/api/site")),
    staleTime: 5 * 60_000,
  });
}

export interface Brand {
  name: string;
  tagline: string;
  mark: string;
  /** False while the first answer is on its way; true once it arrived or failed. */
  settled: boolean;
}

/** The brand in the current language; every field is the fallback until the API answers. */
export function useBrand(): Brand {
  const { lang } = useLanguage();
  const query = useSiteQuery();
  const brand = query.data?.brand;
  return {
    name: brand?.name[lang] ?? BRAND_FALLBACK,
    tagline: brand?.tagline[lang] ?? BRAND_FALLBACK,
    mark: brand?.mark ?? BRAND_FALLBACK,
    settled: !query.isPending,
  };
}
