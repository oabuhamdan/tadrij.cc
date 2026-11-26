/** "The path grows with your contributions" (P01): the latest accepted contributions and a link to the path's contributions page. Hidden while loading, on error and when there are none. */
import { useTranslation } from "react-i18next";
import { useNow } from "../../clock";
import { roadmapPath } from "../../app/shell";
import { Avatar, ButtonLink, DEPTHS } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { relativeAge } from "../contributions/relativeAge";
import styles from "./CommunitySection.module.css";
import { useRecentContributions, type RecentContributionData } from "./useRecentContributions";

export function CommunitySection() {
  const { t } = useTranslation("landing");
  const query = useRecentContributions();
  const items = query.data?.items ?? [];
  const first = items[0];
  if (!first) return null;

  return (
    <section className={styles.section} aria-labelledby="community-title">
      <div className={styles.head}>
        <h2 id="community-title" className={styles.title}>
          {t("community.heading")}
        </h2>
        <p className={styles.intro}>{t("community.intro")}</p>
      </div>
      <ul className={styles.list}>
        {items.map((item) => (
          <li key={`${item.path_slug}-${item.title}-${item.decided_at}`}>
            <RecentItem item={item} />
          </li>
        ))}
      </ul>
      <ButtonLink to={`${roadmapPath(first.path_slug)}/contributions`} variant="secondary" size="md">
        {t("community.all")}
      </ButtonLink>
    </section>
  );
}

/** "<name> added <article> to <topic>, <level>", the title, and "accepted by <owner>, <time>". */
function RecentItem({ item }: { item: RecentContributionData }) {
  const { t } = useTranslation("landing");
  const { t: tDesign } = useTranslation("design-system");
  const { lang } = useLanguage();
  const now = useNow(60_000);
  const age = relativeAge(item.decided_at, now, lang) ?? t("community.justNow");
  const level = tDesign(`depth.${DEPTHS[item.depth - 1] ?? DEPTHS[0]}`);
  const owner = item.owner_name?.[lang];

  return (
    <div className={styles.item}>
      <Avatar name={item.author_name} size={44} decorative />
      <span className={styles.text}>
        <span className={styles.added}>
          <strong dir="auto">{item.author_name}</strong>{" "}
          {t("community.added", { what: t(`community.kind.${item.kind}`), topic: item.topic[lang], level })}
        </span>
        <strong className={styles.what} dir="auto">
          {item.title}
        </strong>
        <span className={styles.accepted}>
          {owner ? t("community.acceptedBy", { owner, age }) : t("community.acceptedAt", { age })}
        </span>
      </span>
    </div>
  );
}
