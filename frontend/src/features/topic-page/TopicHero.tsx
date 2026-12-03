/** The top of a topic page: a student's state chip, the title (h1), the description and the neighbours as links. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { roadmapPath } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import type { ProgressData } from "../my-roadmap/types";
import type {
  MapNodeData,
  NeighbourData,
  PathMapData,
  TopicDetailData,
} from "../roadmap-map/mapTypes";
import { stateWord, studentState } from "../roadmap-map/nodeState";
import styles from "./TopicPage.module.css";

interface TopicHeroProps {
  path: PathMapData;
  node: MapNodeData;
  detail: TopicDetailData;
  progress: ProgressData | undefined;
}

export function TopicHero({ path, node, detail, progress }: TopicHeroProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const own = progress?.nodes.find((item) => item.slug === node.slug);
  const state = own ? studentState(node, own.state) : null;
  return (
    <header className={styles.hero}>
      {state ? (
        <span className={`${styles.chip} ${styles[state] ?? ""}`}>
          {t(`roadmap-map:state.${stateWord(state)}`)}
        </span>
      ) : null}
      <h1 className={styles.title}>{node.title[lang]}</h1>
      {detail.description ? (
        <p className={styles.description}>{detail.description[lang]}</p>
      ) : null}
      <Neighbours
        label={t("roadmap-map:panel.comesAfter")}
        emptyLabel={t("roadmap-map:panel.firstTopic")}
        items={detail.comes_after}
        path={path}
      />
      <Neighbours
        label={t("roadmap-map:panel.leadsTo")}
        items={detail.leads_to}
        path={path}
      />
    </header>
  );
}

/** Links to the neighbouring topics' pages; a fork or milestone has no page, so it links to the path's panel. */
function Neighbours({
  label,
  emptyLabel,
  items,
  path,
}: {
  label: string;
  emptyLabel?: string;
  items: readonly NeighbourData[];
  path: PathMapData;
}) {
  const { lang } = useLanguage();
  if (items.length === 0 && !emptyLabel) return null;
  const href = (slug: string) =>
    path.nodes.find((item) => item.slug === slug)?.kind === "topic"
      ? `${roadmapPath(path.slug)}/${slug}`
      : `${roadmapPath(path.slug)}?topic=${encodeURIComponent(slug)}`;
  return (
    <div className={styles.neighbours}>
      <span className={styles.neighbourLabel}>{label}</span>
      {items.length === 0 ? <span>{emptyLabel}</span> : null}
      {items.map((item) => (
        <Link key={item.slug} to={href(item.slug)} className={styles.neighbour}>
          {item.title[lang]}
        </Link>
      ))}
    </div>
  );
}
