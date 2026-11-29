/** O01 dark hero: "N things wait for you today" and one tile per kind of work, each linking to the screen that finishes it. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Avatar } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { editorLink, studentsLink } from "./editorLink";
import styles from "./AttentionPanel.module.css";
import type { AttentionItem, Overview } from "./useOverview";

interface AttentionPanelProps {
  slug: string;
  attention: Overview["attention"];
  /** The first stalled students, shown as faces on their tile. */
  atRisk: Overview["at_risk"]["items"];
  noStudents: boolean;
}

/** The "things that wait" are the sum of the tiles' counts (spec: hero line computed from the attention tiles). */
export function attentionTotal(attention: readonly AttentionItem[]): number {
  return attention.reduce((sum, item) => sum + item.count, 0);
}

function LevelTile({ slug, item }: { slug: string; item: AttentionItem }) {
  const { t } = useTranslation("owner-overview");
  const detail = item.detail;
  const topic = useLocalized(detail?.topic.title ?? { ar: "", en: "" });
  if (!detail) return null;
  const level = t(`overview.level.${detail.depth}`);
  return (
    <Tile
      href={editorLink(slug, detail.topic.slug, detail.depth)}
      count={item.count}
      title={t("overview.attention.levels_to_update.title", { count: item.count })}
      detail={t("overview.attention.levels_to_update.detail", { topic, level, rate: detail.rate })}
      cta={t("overview.attention.levels_to_update.cta")}
    />
  );
}

function StalledTile({ slug, item, atRisk }: { slug: string; item: AttentionItem; atRisk: AttentionPanelProps["atRisk"] }) {
  const { t } = useTranslation("owner-overview");
  return (
    <Tile
      href={studentsLink(slug, { group: "risk" })}
      count={item.count}
      title={t("overview.attention.students_stalled.title", { count: item.count })}
      detail={t("overview.attention.students_stalled.detail")}
      cta={t("overview.attention.students_stalled.cta")}
      faces={atRisk.slice(0, 3).map((student) => student.name)}
    />
  );
}

interface TileProps {
  href: string;
  count: number;
  title: string;
  detail: string;
  cta: string;
  faces?: string[];
}

function Tile({ href, count, title, detail, cta, faces = [] }: TileProps) {
  return (
    <Link to={href} className={styles.tile}>
      <strong className={styles.count}>{count}</strong>
      <strong className={styles.tileTitle}>{title}</strong>
      <span className={styles.detail}>{detail}</span>
      <span className={styles.foot}>
        <span className={styles.faces} aria-hidden="true">
          {faces.map((name, index) => (
            <span key={`${index}-${name}`} className={styles.ring}>
              <Avatar name={name} size={30} decorative />
            </span>
          ))}
        </span>
        <span className={styles.cta}>{cta}</span>
      </span>
    </Link>
  );
}

export function AttentionPanel({ slug, attention, atRisk, noStudents }: AttentionPanelProps) {
  const { t } = useTranslation("owner-overview");
  const shown = attention.filter((item) => item.count > 0);
  const total = attentionTotal(shown);
  return (
    <section aria-labelledby="overview-hero" className={styles.hero}>
      <div className={styles.copy}>
        <h2 id="overview-hero" className={styles.heading}>
          {total === 0 ? t("overview.hero.none") : t("overview.hero.heading", { count: total })}
        </h2>
        {noStudents ? (
          <span className={styles.lead}>
            <strong>{t("overview.noStudents.title")}</strong> {t("overview.noStudents.body")}
          </span>
        ) : total > 0 ? (
          <span className={styles.lead}>{t("overview.hero.lead")}</span>
        ) : null}
      </div>
      {shown.length > 0 ? (
        <ul aria-label={t("overview.hero.tiles")} className={styles.tiles}>
          {shown.map((item) => (
            <li key={item.kind} className={styles.item}>
              {item.kind === "levels_to_update" ? <LevelTile slug={slug} item={item} /> : <StalledTile slug={slug} item={item} atRisk={atRisk} />}
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
