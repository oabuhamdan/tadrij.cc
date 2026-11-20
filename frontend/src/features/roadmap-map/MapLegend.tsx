/** "Key": what the node signs and the depth ring mean. A visitor sees Available and Locked on the map; Completed and In progress are listed as the design's key does. */
import { useTranslation } from "react-i18next";
import styles from "./MapLegend.module.css";

const SIGNS = ["completed", "inProgress", "available", "locked"] as const;

export function MapLegend() {
  const { t } = useTranslation();
  return (
    <ul className={styles.legend} aria-label={t("roadmap-map:legend.label")}>
      {SIGNS.map((sign) => (
        <li key={sign} className={styles.item}>
          <span
            className={`${styles.dot} ${styles[sign] ?? ""}`}
            aria-hidden="true"
          />
          {t(`roadmap-map:legend.${sign}`)}
        </li>
      ))}
      <li className={styles.item}>
        <span className={styles.ring} aria-hidden="true" />
        {t("roadmap-map:legend.ring")}
      </li>
    </ul>
  );
}
