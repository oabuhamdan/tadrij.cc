/** The footer's "Cookie settings" button: reopens the consent banner; absent while analytics is off. */
import { useTranslation } from "react-i18next";
import { useSiteQuery } from "../seo/useBrand";
import styles from "./CookieSettingsButton.module.css";
import { consent } from "./consent";
import { isMeasurementId } from "./tag";

export function CookieSettingsButton() {
  const { t } = useTranslation("analytics");
  const id = useSiteQuery().data?.ga_measurement_id ?? "";
  if (!isMeasurementId(id)) return null;
  return (
    <button type="button" className={styles.button} onClick={consent.reopen}>
      {t("cookieSettings")}
    </button>
  );
}
