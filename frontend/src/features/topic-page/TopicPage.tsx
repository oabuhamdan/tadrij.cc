/**
 * The page of one topic (`/roadmaps/:slug/:topic`, ADR 0014): description, neighbours, a tab per
 * level with its content, "From the community" and the contribute form of the viewed level, and
 * for a student the complete, undo and Go deeper actions. A fork or milestone has no page and
 * opens in the path's panel. Loads the path's map and the topic; states: skeleton, not found,
 * error with retry.
 */
import { useTranslation } from "react-i18next";
import { Navigate, useParams } from "react-router";
import {
  SiteLayout,
  roadmapPath,
  useViewer,
  usePageTitle,
  PUBLIC_PATHS,
} from "../../app/shell";
import {
  ButtonLink,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useProgress } from "../my-roadmap/useProgress";
import { isPathNotFound, useRoadmapMap } from "../roadmap-map/useRoadmapMap";
import { isTopicNotFound, useTopicDetail } from "../roadmap-map/useTopicDetail";
import { LoadedTopic } from "./LoadedTopic";
import styles from "./TopicPage.module.css";

export function TopicPage() {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const { slug = "", topic = "" } = useParams();
  const { viewer } = useViewer();
  const isStudent = viewer?.panels.includes("student") ?? false;
  const map = useRoadmapMap(slug);
  const detail = useTopicDetail(slug, topic);
  const progress = useProgress(slug, isStudent);
  const node = map.data?.nodes.find((item) => item.slug === topic);
  const title =
    map.data && node
      ? `${node.title[lang]} · ${map.data.title[lang]}`
      : undefined;
  usePageTitle(title);
  // Enrolled students go back to their own map; a visitor, or a student not on this path, to the public one.
  const mapAddress = progress.data
    ? `/my/roadmap?path=${encodeURIComponent(slug)}`
    : roadmapPath(slug);

  return (
    <SiteLayout
      active="roadmaps"
      back={{ to: mapAddress, label: t("topic-page:backLabel") }}
      crumb={node?.title[lang]}
    >
      <div className={styles.page}>
        {map.isPending ||
        detail.isPending ||
        (isStudent && progress.isPending) ? (
          <LoadingState label={t("topic-page:loading")} />
        ) : isPathNotFound(map.error) || isPathNotFound(detail.error) ? (
          <EmptyState
            headingLevel={1}
            title={t("topic-page:pathNotFound.title")}
            body={t("topic-page:pathNotFound.body")}
            primaryAction={
              <ButtonLink to={PUBLIC_PATHS.roadmaps}>
                {t("topic-page:pathNotFound.link")}
              </ButtonLink>
            }
          />
        ) : map.isError || detail.isError ? (
          isTopicNotFound(detail.error) ? (
            <MissingTopic slug={slug} />
          ) : (
            <ErrorState
              title={t("topic-page:error.title")}
              body={t("topic-page:error.body")}
              onRetry={() => {
                void map.refetch();
                void detail.refetch();
              }}
            />
          )
        ) : !node ? (
          <MissingTopic slug={slug} />
        ) : detail.data.kind !== "topic" ? (
          <Navigate
            to={`${roadmapPath(slug)}?topic=${encodeURIComponent(topic)}`}
            replace
          />
        ) : (
          <LoadedTopic
            path={map.data}
            node={node}
            detail={detail.data}
            progress={progress.data}
          />
        )}
      </div>
    </SiteLayout>
  );
}

/** The path exists but has no such topic: a link back to its map. */
function MissingTopic({ slug }: { slug: string }) {
  const { t } = useTranslation();
  return (
    <EmptyState
      headingLevel={1}
      title={t("topic-page:topicNotFound.title")}
      body={t("topic-page:topicNotFound.body")}
      primaryAction={
        <ButtonLink to={roadmapPath(slug)}>
          {t("topic-page:topicNotFound.link")}
        </ButtonLink>
      }
    />
  );
}
