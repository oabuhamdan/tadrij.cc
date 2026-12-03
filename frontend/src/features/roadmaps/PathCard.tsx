/** One path of the catalogue: drawing, title, tag, summary and, for a live path, hours at the chosen depth, owner and "Open the map". A coming-soon path is dashed and offers "Notify me" only. */
import { Trans, useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath, PUBLIC_PATHS } from "../../app/shell";
import { Avatar, ButtonLink, Tag, type Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { PathCardArt } from "./PathCardArt";
import { PathStops } from "./PathStops";
import styles from "./PathCard.module.css";
import type { PathCardData } from "./usePathCards";

interface PathCardProps {
  path: PathCardData;
  depth: Depth;
}

export function PathCard({ path, depth }: PathCardProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const title = useLocalized(path.title);
  const summary = useLocalized(path.summary);
  const fieldName = useLocalized(path.field.name);
  const ownerName = useLocalized(path.owner?.name ?? { ar: "", en: "" });
  const live = path.status === "live";
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  const hours = path.hours?.[depth];
  const linkTitle = <span className="visually-hidden">{t("roadmaps:linkPath", { title })}</span>;

  return (
    <article className={`${styles.card} ${live ? "" : styles.soon}`}>
      <PathCardArt path={path} />
      <div className={styles.body}>
        <div className={styles.head}>
          {live && path.audience ? (
            <Tag tone="level">{t(`roadmaps:audience.${path.audience}`)}</Tag>
          ) : (
            <Tag tone="soon">{t("roadmaps:comingSoon")}</Tag>
          )}
          {live ? <span className={styles.field}>{t("roadmaps:inField", { field: fieldName })}</span> : null}
        </div>
        <h2 className={styles.title}>{title}</h2>
        <p className={styles.summary}>{summary}</p>
        {live ? (
          <div className={styles.facts}>
            {hours !== undefined ? (
              <span className={styles.fact}>
                <strong className={styles.number}>{number.format(hours)}</strong>
                <span className={styles.caption}>
                  {t("roadmaps:hours", { count: hours, depth: t(`design-system:depth.${depth}`) })}
                </span>
              </span>
            ) : null}
            {path.stop_count > 0 ? (
              <span className={styles.fact}>
                <strong className={styles.number}>{number.format(path.stop_count)}</strong>
                <span className={styles.caption}>{t("roadmaps:stops", { count: path.stop_count })}</span>
              </span>
            ) : null}
            {path.owner ? (
              <span className={styles.owner}>
                <Avatar
                  name={ownerName}
                  size={24}
                  decorative
                  portrait={path.owner.portrait ?? undefined}
                  photoUrl={path.owner.photo_url}
                />
                <Trans
                  i18nKey="roadmaps:curatedBy"
                  values={{ name: ownerName }}
                  components={{ owner: <Link className={styles.ownerLink} to={`/trainers/${path.owner.slug}`} /> }}
                />
              </span>
            ) : null}
          </div>
        ) : null}
        <div className={styles.actions}>
          {live ? <PathStops steps={path.steps} pathTitle={title} /> : null}
          {live ? (
            <ButtonLink to={roadmapPath(path.slug)}>
              {t("roadmaps:openMap")}
              {linkTitle}
            </ButtonLink>
          ) : (
            <ButtonLink to={PUBLIC_PATHS.contact} variant="secondary">
              {t("roadmaps:notifyMe")}
              {linkTitle}
            </ButtonLink>
          )}
        </div>
      </div>
    </article>
  );
}
