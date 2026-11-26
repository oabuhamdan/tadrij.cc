/** The four status tabs with their counts (design S06): toggle buttons, the chosen one is `aria-pressed`. */
import { useTranslation } from "react-i18next";
import styles from "./ContributionTabs.module.css";
import { TABS, type Tab } from "./statusGroup";

export type TabCounts = Record<Tab, number>;

interface ContributionTabsProps {
  selected: Tab;
  /** Null until the first answer: the numbers are left blank rather than guessed. */
  counts: TabCounts | null;
  onSelect: (tab: Tab) => void;
}

export function ContributionTabs({ selected, counts, onSelect }: ContributionTabsProps) {
  const { t } = useTranslation("contributions");
  return (
    <div role="group" aria-label={t("my.tabs")} className={styles.tabs}>
      {TABS.map((tab) => (
        <button
          key={tab}
          type="button"
          className={styles.tab}
          aria-pressed={tab === selected}
          onClick={() => {
            onSelect(tab);
          }}
        >
          <strong className={styles.count}>{counts ? counts[tab] : "–"}</strong>
          <span>{t(`my.tab.${tab}`)}</span>
        </button>
      ))}
    </div>
  );
}
