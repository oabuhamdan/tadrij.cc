/** "The path they own": one live path with its summary, topic count and an "Open the map" button. */
import { useTranslation } from "react-i18next";
import { roadmapPath } from "../../app/shell";
import { ButtonLink, Card } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import styles from "./OwnedPathCard.module.css";
import type { TrainerProfileData } from "./useTrainerProfile";

export function OwnedPathCard({
  path,
}: {
  path: TrainerProfileData["owned_paths"][number];
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const title = useLocalized(path.title);
  const summary = useLocalized(path.summary);
  const count = new Intl.NumberFormat(lang, { numberingSystem: "latn" }).format(
    path.topic_count,
  );

  return (
    <Card className={styles.card}>
      <div className={styles.body}>
        <h3 className={styles.title}>{title}</h3>
        <p className={styles.summary}>{summary}</p>
        <span className={styles.count}>
          {t("trainers:profile.topicCount", {
            count: path.topic_count,
            formatted: count,
          })}
        </span>
      </div>
      <ButtonLink to={roadmapPath(path.slug)}>
        {t("trainers:profile.openMap")}
        <span className="visually-hidden"> {title}</span>
      </ButtonLink>
    </Card>
  );
}
