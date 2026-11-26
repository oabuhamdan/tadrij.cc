/** The open level of a topic: summary and time, outcomes, resources and the unticked checklist; or the "more depth is coming soon" note when the owner has not written it. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import type { LevelData } from "./mapTypes";
import type { ChecklistExtras } from "./studentExtras";
import styles from "./LevelView.module.css";
import { ResourceCard } from "./ResourceCard";

export function DeeperComingSoon() {
  const { t } = useTranslation();
  return (
    <div className={styles.soon}>
      <strong>{t("roadmap-map:panel.soon.title")}</strong>
      <span>{t("roadmap-map:panel.soon.body")}</span>
    </div>
  );
}

export function LevelView({
  level,
  checklist,
}: {
  level: LevelData;
  /** A student sees each row as done or not done; a visitor sees empty boxes. */
  checklist?: ChecklistExtras;
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <div className={styles.level}>
      <div className={styles.summary}>
        <span className={styles.summaryText}>{level.summary[lang]}</span>
        <span className={styles.time}>
          {t("roadmap-map:panel.time", {
            time: t("roadmap-map:depth.hours", { count: level.hours }),
          })}
        </span>
      </div>
      <section className={styles.block}>
        <h3 className={styles.heading}>{t("roadmap-map:panel.outcomes")}</h3>
        <ul className={styles.list}>
          {level.outcomes.map((outcome) => (
            <li key={outcome.en}>{outcome[lang]}</li>
          ))}
        </ul>
      </section>
      <section className={styles.block}>
        <h3 className={styles.heading}>{t("roadmap-map:panel.resources")}</h3>
        <ul className={styles.resources}>
          {level.resources.map((resource) => (
            <ResourceCard key={resource.title.en} resource={resource} />
          ))}
        </ul>
      </section>
      <section className={styles.checklist}>
        <h3 className={styles.heading}>{t("roadmap-map:panel.checklist")}</h3>
        <ul className={styles.items}>
          {level.checklist.map((item) => (
            <li key={item.en} className={styles.item}>
              <span
                className={`${styles.box} ${checklist?.done ? styles.boxDone : ""}`}
                aria-hidden="true"
              />
              {item[lang]}
              {checklist ? (
                <span className={styles.status}>
                  {checklist.done ? checklist.doneLabel : checklist.notDoneLabel}
                </span>
              ) : null}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
