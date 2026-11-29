/** "Go deeper?": shown only when the API sends a written deeper level worth offering. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./GoDeeperCard.module.css";
import { roadmapLink } from "./roadmapLink";
import type { DeeperData } from "./useDashboard";

export function GoDeeperCard({ deeper }: { deeper: DeeperData }) {
  const { t } = useTranslation();
  const topic = useLocalized(deeper.topic.title);
  const summary = useLocalized(deeper.summary);
  const depth = t(`design-system:depth.${deeper.depth}`);
  return (
    <section className={styles.card} aria-labelledby="dashboard-deeper">
      <span className={styles.body}>
        <h2 id="dashboard-deeper" className={styles.title}>{t("dashboard:deeper.title", { topic })}</h2>
        <span className={styles.text}>{summary}</span>
      </span>
      <ButtonLink to={roadmapLink(deeper.path.slug, deeper.topic.slug, deeper.depth)} variant="accent" size="md">
        {t("dashboard:deeper.start", { depth })}
      </ButtonLink>
    </section>
  );
}
