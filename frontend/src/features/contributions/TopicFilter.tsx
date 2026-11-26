/** Topic pills of the contributions page: "All" first, then the topics that have accepted contributions; the chosen one is `aria-pressed`. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./TopicFilter.module.css";
import type { PathOverviewData } from "./usePathOverview";

interface TopicFilterProps {
  topics: PathOverviewData["topics"];
  /** The chosen topic slug, null for all. */
  selected: string | null;
  onSelect: (slug: string | null) => void;
}

export function TopicFilter({ topics, selected, onSelect }: TopicFilterProps) {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  return (
    <div role="group" aria-label={t("page.filter")} className={styles.pills}>
      <button
        type="button"
        className={styles.pill}
        aria-pressed={selected === null}
        onClick={() => {
          onSelect(null);
        }}
      >
        {t("page.all")}
      </button>
      {topics.map((topic) => (
        <button
          key={topic.slug}
          type="button"
          className={styles.pill}
          aria-pressed={selected === topic.slug}
          onClick={() => {
            onSelect(topic.slug);
          }}
        >
          {topic.title[lang]}
        </button>
      ))}
    </div>
  );
}
