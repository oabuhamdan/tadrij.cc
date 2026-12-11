/** "Paths open now" (P01): up to three live paths as cards linking to their maps, a "and N more" line when there are more, with loading, error and (hidden) empty states. */
import type { UseQueryResult } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS, roadmapPath } from "../../app/shell";
import { Avatar, Card, ErrorState, LoadingState, Tag, Thumb } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./OpenPaths.module.css";
import { SHOWN, type PathCardData } from "./useOpenPaths";

export function OpenPaths({ query }: { query: UseQueryResult<PathCardData[]> }) {
  const { t } = useTranslation("landing");
  if (query.isPending) return <LoadingState label={t("paths.loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("paths.error.title")}
        body={t("paths.error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  const shown = query.data.slice(0, SHOWN);
  if (shown.length === 0) return null;
  const more = query.data.length - shown.length;

  return (
    <section className={styles.section} aria-labelledby="open-paths-title">
      <div className={styles.head}>
        <h2 id="open-paths-title" className={styles.title}>
          {t("paths.heading")}
        </h2>
        <Link to={PUBLIC_PATHS.roadmaps} className={styles.all}>
          {t("paths.all")}
        </Link>
      </div>
      <ul className={styles.grid}>
        {shown.map((path) => (
          <li key={path.slug}>
            <OpenPathCard path={path} />
          </li>
        ))}
      </ul>
      {more > 0 ? (
        <p className={styles.more}>
          {t("paths.more", { count: more })}{" "}
          <Link to={PUBLIC_PATHS.roadmaps} className={styles.all}>
            {t("paths.all")}
          </Link>
        </p>
      ) : null}
    </section>
  );
}

/** One live path: cover, audience tag, title, summary, step chips, owner and the hours range. */
function OpenPathCard({ path }: { path: PathCardData }) {
  const { t } = useTranslation("landing");
  const { lang } = useLanguage();
  const join = new Intl.ListFormat(lang, { type: "disjunction" });
  const number = new Intl.NumberFormat(lang, { numberingSystem: "latn" });
  const title = path.title[lang];
  const ownerName = path.owner?.name[lang] ?? "";

  return (
    <Card to={roadmapPath(path.slug)} radius="card-lg" className={styles.card}>
      <div className={styles.cover}>
        <Thumb coverUrl={path.cover_url} height={210} decorative />
        {path.audience ? (
          <span className={styles.tag}>
            <Tag tone="level">{t(`audience.${path.audience}`)}</Tag>
          </span>
        ) : null}
      </div>
      <div className={styles.body}>
        <strong className={styles.cardTitle}>{title}</strong>
        <span className={styles.summary}>{path.summary[lang]}</span>
        <span className={styles.chips}>
          {path.steps.map((step) => (
            <span key={step.topics.map((topic) => topic.slug).join("+")} className={styles.chip} dir="auto">
              {join.format(step.topics.map((topic) => topic.short_title[lang]))}
            </span>
          ))}
        </span>
        <span className={styles.foot}>
          {path.owner ? (
            <span className={styles.owner}>
              <Avatar
                name={ownerName}
                size={38}
                decorative
                portrait={path.owner.portrait ?? undefined}
                photoUrl={path.owner.photo_url}
              />
              <span className={styles.ownerText}>{t("paths.curatedBy", { name: ownerName })}</span>
            </span>
          ) : (
            <span />
          )}
          {path.hours ? (
            <span className={styles.hours}>
              {t("paths.hours", {
                min: number.format(path.hours.essentials),
                max: number.format(path.hours.mastery),
              })}
            </span>
          ) : null}
        </span>
      </div>
    </Card>
  );
}
