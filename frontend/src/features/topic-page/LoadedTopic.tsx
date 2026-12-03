/** A loaded topic page: hero, then the levels with their community beside the step details. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import type { ProgressData } from "../my-roadmap/types";
import { studentPanel } from "../my-roadmap/studentPanel";
import { useUnlocking } from "../my-roadmap/useUnlocking";
import type {
  MapNodeData,
  PathMapData,
  TopicDetailData,
} from "../roadmap-map/mapTypes";
import { LevelCommunity } from "./LevelCommunity";
import { LevelSection } from "./LevelSection";
import { StepDetails } from "./StepDetails";
import { TopicHero } from "./TopicHero";
import styles from "./TopicPage.module.css";
import { useLevelParam } from "./useLevelParam";

interface LoadedTopicProps {
  path: PathMapData;
  node: MapNodeData;
  detail: TopicDetailData;
  /** A student's progress on this path; undefined for a visitor (or when it could not load). */
  progress: ProgressData | undefined;
}

export function LoadedTopic({ path, node, detail, progress }: LoadedTopicProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const unlocking = useUnlocking(path.slug, path.nodes);
  const { tryOut, level, setLevel } = useLevelParam(
    progress?.effective_target ?? null,
    detail.levels.length,
  );
  const student = progress
    ? studentPanel(
        { node, progress, unlocking, t, lang, onChosen: () => undefined },
        detail,
      )
    : undefined;
  const open = detail.levels.find((item) => item.depth === level);

  return (
    <>
      <TopicHero path={path} node={node} detail={detail} progress={progress} />
      <div className={styles.layout}>
        <div className={styles.main}>
          <LevelSection
            detail={detail}
            level={level}
            tryOut={tryOut}
            onLevel={setLevel}
            student={student}
          />
          {open ? (
            <LevelCommunity path={path} node={node} depth={level} />
          ) : null}
        </div>
        <StepDetails path={path} />
      </div>
    </>
  );
}
