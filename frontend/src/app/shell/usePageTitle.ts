/** Sets the tab title: "{{title}} · Masar", or the brand alone on Home (no title). */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";

export function usePageTitle(title?: string): void {
  const { t } = useTranslation();
  const full = title ? t("app:pageTitle", { title }) : t("app:brand");
  useEffect(() => {
    document.title = full;
  }, [full]);
}
