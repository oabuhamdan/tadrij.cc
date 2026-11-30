/** "Path health" (A01): each path with cover, owner, status, topic count and published courses. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar, Tag, Thumb, type TagTone } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./PathHealth.module.css";
import { formatCount } from "./numberFormat";
import { OverviewSection } from "./OverviewSection";
import type { Overview } from "./useOverview";

type PathRow = Overview["paths"][number];

/** design note: draft is a warning (amber), coming soon is dashed, live is a check. */
const STATUS_TONE: Record<string, TagTone> = { live: "accepted", coming_soon: "soon", draft: "owner" };

export function PathHealth({ paths }: { paths: Overview["paths"] }) {
  const { t } = useTranslation();
  return (
    <OverviewSection
      flush
      title={t("admin-users:overview.paths.title")}
      aside={
        <Link to="/admin/paths" className={styles.manage}>
          {t("admin-users:overview.paths.manage")}
        </Link>
      }
    >
      {paths.length === 0 ? (
        <p className={styles.empty}>{t("admin-users:overview.paths.empty")}</p>
      ) : (
        <table className={styles.table}>
          <caption className="visually-hidden">{t("admin-users:overview.paths.title")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("admin-users:overview.paths.columns.path")}</th>
              <th scope="col">{t("admin-users:overview.paths.columns.owner")}</th>
              <th scope="col">{t("admin-users:overview.paths.columns.status")}</th>
              <th scope="col">{t("admin-users:overview.paths.columns.topics")}</th>
              <th scope="col">{t("admin-users:overview.paths.columns.courses")}</th>
            </tr>
          </thead>
          <tbody>
            {paths.map((path) => (
              <PathRowView key={path.slug} path={path} />
            ))}
          </tbody>
        </table>
      )}
    </OverviewSection>
  );
}

function PathRowView({ path }: { path: PathRow }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <tr>
      <th scope="row" className={styles.path}>
        <span className={styles.cover}>
          <Thumb coverUrl={path.cover_url} height={36} decorative />
        </span>
        <strong>{path.title[lang]}</strong>
      </th>
      <td>
        {path.owner ? (
          <span className={styles.owner}>
            <Avatar name={path.owner.name[lang]} size={30} decorative />
            {path.owner.name[lang]}
          </span>
        ) : (
          <span className={styles.none}>{t("admin-users:overview.paths.noOwner")}</span>
        )}
      </td>
      <td>
        <Tag tone={STATUS_TONE[path.status] ?? "level"}>{t(`admin-users:overview.paths.status.${path.status}`, { defaultValue: path.status })}</Tag>
      </td>
      <td className={styles.number}>{formatCount(path.topic_count)}</td>
      <td className={styles.number}>{formatCount(path.published_course_count)}</td>
    </tr>
  );
}
