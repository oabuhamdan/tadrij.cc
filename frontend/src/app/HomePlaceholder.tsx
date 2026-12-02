import { useTranslation } from "react-i18next";
import { useBrand } from "../features/seo/useBrand";
import { formatDateTime, useNow, useTimeZone } from "../clock";
import { useLanguage } from "../i18n/useLanguage";
import styles from "./Page.module.css";
import { SiteLayout, usePageTitle } from "./shell";

/** Placeholder `/` until a feature (item 8's landing) serves it: brand, status, the app clock. */
export function HomePlaceholder() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const brand = useBrand();
  const now = useNow();
  const zone = useTimeZone();
  usePageTitle();
  // 24-hour time so the frozen sample instant reads "17:00" (spec feature 3 journeys).
  const time = formatDateTime(now, lang, zone, { hourCycle: "h23" });
  return (
    <SiteLayout>
      <div className={styles.page}>
        <h1 className={styles.title}>{brand.name}</h1>
        <p className={styles.text}>{t("app:home.building")}</p>
        <p className={styles.muted} data-testid="home-now">
          {t("app:home.now", { time, zone })}
        </p>
      </div>
    </SiteLayout>
  );
}
