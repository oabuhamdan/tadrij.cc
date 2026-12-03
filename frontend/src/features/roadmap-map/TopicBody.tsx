/** What the side panel shows under a topic's title: the level's goal, hours and "Open step" for a topic; the description, neighbours and branches for a fork; the description for a milestone. */
import { useTranslation } from "react-i18next";
import { ButtonLink, DEPTHS, type Depth } from "../../design-system";
import { useViewer } from "../../app/shell";
import { useLanguage } from "../../i18n/useLanguage";
import { topicPath } from "../topic-page/topicPath";
import { ForkPanel } from "./ForkPanel";
import { chosenDepth } from "./levelChoice";
import type {
  MapNodeData,
  NeighbourData,
  PathMapData,
  TopicDetailData,
} from "./mapTypes";
import type { StudentExtras } from "./studentExtras";
import styles from "./TopicPanel.module.css";

interface TopicBodyProps {
  path: PathMapData;
  node: MapNodeData;
  detail: TopicDetailData;
  /** The path page's depth (the visitor's try-out or the student's saved target); the panel never changes it. */
  depth: Depth;
  onSelect: (slug: string) => void;
  /** What a student's page adds for a fork: the saved branch choice. */
  student?: StudentExtras;
}

function Neighbours({
  label,
  emptyLabel,
  items,
  onSelect,
}: {
  label: string;
  emptyLabel?: string;
  items: readonly NeighbourData[];
  onSelect: (slug: string) => void;
}) {
  const { lang } = useLanguage();
  if (items.length === 0 && !emptyLabel) return null;
  return (
    <div className={styles.neighbours}>
      <span className={styles.neighbourLabel}>{label}</span>
      {items.length === 0 ? <span>{emptyLabel}</span> : null}
      {items.map((item) => (
        <button
          key={item.slug}
          type="button"
          className={styles.neighbour}
          onClick={() => {
            onSelect(item.slug);
          }}
        >
          {item.title[lang]}
        </button>
      ))}
    </div>
  );
}

/**
 * A topic's summary at the page's depth cut back to the deepest written level; when that
 * level is not written the line says more depth is coming soon and "Open step" opens the deepest.
 */
function TopicSummary({
  path,
  node,
  detail,
  depth,
}: Pick<TopicBodyProps, "path" | "node" | "detail" | "depth">) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const written = detail.levels.length;
  const chosen = chosenDepth(null, depth, written);
  const level = detail.levels.find((item) => item.depth === chosen);
  const depthWritten = DEPTHS.indexOf(depth) < written;
  return (
    <div className={styles.summary}>
      <p className={styles.goal}>
        {level && depthWritten
          ? level.summary[lang]
          : t("roadmap-map:panel.soon.title")}
      </p>
      {level ? (
        <span className={styles.hours}>
          {t("roadmap-map:depth.hours", { count: level.hours })}
        </span>
      ) : null}
      <ButtonLink to={topicPath(path.slug, node.slug, chosen)} arrow>
        {t("roadmap-map:panel.openStep")}
      </ButtonLink>
    </div>
  );
}

export function TopicBody({
  path,
  node,
  detail,
  depth,
  onSelect,
  student,
}: TopicBodyProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const { viewer } = useViewer();
  if (detail.kind === "topic") {
    return (
      <div className={styles.body}>
        <TopicSummary path={path} node={node} detail={detail} depth={depth} />
      </div>
    );
  }
  return (
    <div className={styles.body}>
      {detail.description ? (
        <p className={styles.description}>{detail.description[lang]}</p>
      ) : null}
      <Neighbours
        label={t("roadmap-map:panel.comesAfter")}
        emptyLabel={t("roadmap-map:panel.firstTopic")}
        items={detail.comes_after}
        onSelect={onSelect}
      />
      <Neighbours
        label={t("roadmap-map:panel.leadsTo")}
        items={detail.leads_to}
        onSelect={onSelect}
      />
      {detail.kind === "fork" ? (
        <ForkPanel
          branches={detail.leads_to}
          nodes={path.nodes}
          isVisitor={!viewer}
          onSelect={onSelect}
          student={student?.fork}
        />
      ) : null}
    </div>
  );
}
