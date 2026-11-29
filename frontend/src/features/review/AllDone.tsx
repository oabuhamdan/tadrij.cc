/** The "inbox is empty" panel, shown when nothing waits; links to the public community page and the overview. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ButtonLink } from "../../design-system";
import { PANEL_PATHS, roadmapPath } from "../../app/shell";
import styles from "./AllDone.module.css";

export function AllDone({ slug }: { slug: string }) {
  const { t } = useTranslation("review");
  return (
    <section className={styles.done} aria-labelledby="all-done-title">
      <svg viewBox="0 0 120 120" aria-hidden="true" className={styles.mark}>
        <circle cx="60" cy="60" r="54" className={styles.disc} />
        <path d="M36 62l16 16 32-34" className={styles.tick} />
      </svg>
      <h2 id="all-done-title" className={styles.title}>
        {t("allDone.title")}
      </h2>
      <p className={styles.body}>{t("allDone.body")}</p>
      <div className={styles.links}>
        <ButtonLink to={`${roadmapPath(slug)}/contributions`} variant="accent" size="md">
          {t("allDone.seeAccepted")}
        </ButtonLink>
        <Link to={PANEL_PATHS.owner.overview} className={styles.back}>
          {t("allDone.backToOverview")}
        </Link>
      </div>
    </section>
  );
}
