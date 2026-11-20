/** P03 header: path title, summary, topic count, community links, and the owner who curates the path with the last review date. */
import { useTranslation } from "react-i18next";
import { Avatar } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import type { PathMapData } from "./mapTypes";
import styles from "./PathHeader.module.css";
import { PathLinks } from "./PathLinks";
import { formatReviewDate } from "./reviewDate";

export function PathHeader({ path }: { path: PathMapData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const title = useLocalized(path.title);
  const summary = useLocalized(path.summary);
  const ownerName = useLocalized(path.owner.name);
  const reviewed = path.last_reviewed_on
    ? formatReviewDate(path.last_reviewed_on, lang)
    : null;

  return (
    <section className={styles.header}>
      <div className={styles.text}>
        <h1 className={styles.title}>{title}</h1>
        <p className={styles.summary}>{summary}</p>
        {path.topic_count > 0 ? (
          <p className={styles.count}>
            {t("roadmap-map:topics", { count: path.topic_count })}
          </p>
        ) : null}
        <PathLinks links={path.links} />
      </div>
      <div className={styles.owner}>
        <Avatar
          name={ownerName}
          size={44}
          decorative
          portrait={path.owner.portrait ?? undefined}
          photoUrl={path.owner.photo_url}
        />
        <span className={styles.ownerText}>
          <span className={styles.ownerLabel}>
            {t("roadmap-map:curatedBy")}
          </span>
          <strong className={styles.ownerName}>{ownerName}</strong>
          {reviewed ? (
            <span className={styles.ownerLabel}>
              {t("roadmap-map:lastReview", { date: reviewed })}
            </span>
          ) : null}
        </span>
      </div>
    </section>
  );
}
