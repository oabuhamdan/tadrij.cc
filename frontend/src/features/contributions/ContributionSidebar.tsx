/** The contributions page's side column: top contributors of the last 30 days and "What does the owner accept?". */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ContributionSidebar.module.css";
import type { PathOverviewData } from "./usePathOverview";

const RULES = ["free", "level", "language", "why"] as const;

export function TopContributors({ people }: { people: PathOverviewData["top_contributors"] }) {
  const { t } = useTranslation("contributions");
  const { lang } = useLanguage();
  const join = new Intl.ListFormat(lang, { type: "conjunction" });
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  return (
    <section className={styles.box} aria-labelledby="top-contributors-title">
      <h2 id="top-contributors-title" className={styles.heading}>
        {t("page.top.title")}
      </h2>
      {people.length === 0 ? (
        <p className={styles.empty}>{t("page.top.empty")}</p>
      ) : (
        <ul className={styles.people}>
          {people.map((person) => (
            <li key={person.name} className={styles.person}>
              <Avatar name={person.name} size={40} decorative />
              <span className={styles.who}>
                <strong dir="auto">{person.name}</strong>
                <span className={styles.topics}>{join.format(person.topics.map((topic) => topic[lang]))}</span>
              </span>
              <span className={styles.count}>{number.format(person.count)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function OwnerAccepts() {
  const { t } = useTranslation("contributions");
  return (
    <section className={`${styles.box} ${styles.accepts}`} aria-labelledby="owner-accepts-title">
      <h2 id="owner-accepts-title" className={styles.heading}>
        {t("page.accepts.title")}
      </h2>
      <ul className={styles.rules}>
        {RULES.map((rule) => (
          <li key={rule}>{t(`page.accepts.${rule}`)}</li>
        ))}
      </ul>
    </section>
  );
}
