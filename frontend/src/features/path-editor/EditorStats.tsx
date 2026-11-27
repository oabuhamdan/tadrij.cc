/** The four stat chips under the header; the last two (gaps to fill) turn amber while above zero. */
import { useTranslation } from "react-i18next";
import type { EditorOverview } from "./usePathEditor";
import styles from "./EditorStats.module.css";

const FORMAT = new Intl.NumberFormat("en", { numberingSystem: "latn" });

export function EditorStats({ stats }: { stats: EditorOverview["stats"] }) {
  const { t } = useTranslation("path-editor");
  const chips = [
    { key: "topics", value: stats.topics, warn: false },
    { key: "resources", value: stats.resources, warn: false },
    { key: "unavailableLevels", value: stats.unavailable_levels, warn: true },
    { key: "missingDetails", value: stats.resources_missing_details, warn: true },
  ];
  return (
    <ul className={styles.stats} aria-label={t("stats.label")}>
      {chips.map((chip) => (
        <li key={chip.key} className={styles.chip}>
          <strong className={chip.warn && chip.value > 0 ? styles.warn : styles.value}>{FORMAT.format(chip.value)}</strong>
          <span className={styles.caption}>{t(`stats.${chip.key}`, { count: chip.value })}</span>
        </li>
      ))}
    </ul>
  );
}
