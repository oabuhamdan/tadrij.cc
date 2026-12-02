/** Sets the tab title: "{{title}} · {{brand}}", or the brand alone on Home (no title); plus the page meta. */
import { useTranslation } from "react-i18next";
import { usePageMeta, type PageMeta } from "../../features/seo/usePageMeta";
import { useBrand } from "../../features/seo/useBrand";

/** `options` adds a description or forces noindex; panels and account pages are noindex anyway. */
export function usePageTitle(title?: string, options: Omit<PageMeta, "title"> = {}): void {
  const { t } = useTranslation();
  const brand = useBrand();
  const full = title ? t("app:pageTitle", { title }) : brand.name;
  usePageMeta({ ...options, title: brand.settled ? full : undefined });
}
