/**
 * S03: the student's page `/my/roadmap` in the student panel. One path's header, the target depth
 * switch (saved), the server's percent and Continue, and the same map and list as the visitor's with
 * the student's node states and rings. States: skeleton, error with retry, empty ("no live path").
 */
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { useLanguage } from "../../i18n/useLanguage";
import {
  PanelLayout,
  PANEL_PATHS,
  PUBLIC_PATHS,
  useViewer,
  usePageTitle,
} from "../../app/shell";
import {
  ButtonLink,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { topicPath } from "../topic-page/topicPath";
import { ShareProgressPanel } from "../progress-card/ShareProgressPanel";
import { DepthTryOut } from "../roadmap-map/DepthTryOut";
import {
  depthNumber,
  nodesAtDepth,
  pathWithNodes,
  withoutHidden,
} from "../roadmap-map/depthView";
import type { PathMapData } from "../roadmap-map/mapTypes";
import { MapLegend } from "../roadmap-map/MapLegend";
import { MapView } from "../roadmap-map/MapView";
import { NodeList } from "../roadmap-map/NodeList";
import { PathHeader } from "../roadmap-map/PathHeader";
import { TopicMissing, TopicPanel } from "../roadmap-map/TopicPanel";
import { useMapParams } from "../roadmap-map/useMapParams";
import { usePhone } from "../roadmap-map/usePhone";
import { ViewTabs } from "../roadmap-map/ViewTabs";
import { ContinueButton } from "./ContinueButton";
import styles from "./MyRoadmapPage.module.css";
import { ProgressBar } from "./ProgressBar";
import { studentMaps } from "./studentMaps";
import { studentPanel } from "./studentPanel";
import type { ProgressData } from "./types";
import { useMyRoadmap, type MyRoadmapState } from "./useMyRoadmap";
import { useSaveTarget } from "./useSaveTarget";
import { useUnlocking } from "./useUnlocking";

export function MyRoadmapPage() {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const state = useMyRoadmap(viewer?.panels.includes("student") ?? false);
  const title = useLocalized(
    state.status === "ready" ? state.path.title : { ar: "", en: "" },
  );
  usePageTitle(state.status === "ready" ? title : undefined);

  return (
    <PanelLayout
      panel="student"
      active="roadmap"
      back={{
        to: PANEL_PATHS.student.overview,
        label: t("my-roadmap:back"),
      }}
      crumb={
        state.status === "ready"
          ? t("my-roadmap:crumb", { title })
          : t("my-roadmap:title")
      }
    >
      <div className={styles.page}>
        <PageBody state={state} />
      </div>
    </PanelLayout>
  );
}

function PageBody({ state }: { state: MyRoadmapState }) {
  const { t } = useTranslation();
  if (state.status === "loading") {
    return <LoadingState label={t("my-roadmap:loading")} />;
  }
  if (state.status === "error") {
    return (
      <ErrorState
        title={t("my-roadmap:error.title")}
        body={t("my-roadmap:error.body")}
        onRetry={state.retry}
      />
    );
  }
  if (state.status === "empty") {
    return (
      <EmptyState
        headingLevel={1}
        title={t("my-roadmap:empty.title")}
        body={t("my-roadmap:empty.body")}
        primaryAction={
          <ButtonLink to={PUBLIC_PATHS.roadmaps}>
            {t("my-roadmap:empty.link")}
          </ButtonLink>
        }
      />
    );
  }
  return <LoadedRoadmap path={state.path} progress={state.progress} />;
}

function LoadedRoadmap({
  path: fullPath,
  progress,
}: {
  path: PathMapData;
  progress: ProgressData;
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const params = useMapParams();
  const navigate = useNavigate();
  const phone = usePhone();
  const saveTarget = useSaveTarget(fullPath.slug);
  // depth-maps: the map at the saved target depth, without the topics the server marks hidden.
  const hidden = new Set(
    progress.nodes.filter((item) => item.hidden).map((item) => item.slug),
  );
  const path = pathWithNodes(
    fullPath,
    withoutHidden(
      nodesAtDepth(fullPath.nodes, depthNumber(progress.effective_target)),
      hidden,
    ),
  );
  const unlocking = useUnlocking(path.slug, path.nodes);
  const { states, completedDepths } = studentMaps(path.nodes, progress);
  const selectedNode = path.nodes.find((node) => node.slug === params.topic);
  const selected = selectedNode?.slug ?? null;
  const unknownTopic =
    params.topic !== null &&
    !fullPath.nodes.some((node) => node.slug === params.topic);

  return (
    <>
      <PathHeader path={path} compact={phone} />
      <ShareProgressPanel slug={path.slug} title={path.title} />
      <section className={styles.controls} aria-label={t("my-roadmap:progress.label")}>
        <DepthTryOut
          hours={path.hours}
          depth={progress.effective_target}
          onChange={(depth) => {
            saveTarget.mutate(depth);
          }}
        />
        <div className={styles.progress}>
          <ProgressBar
            percent={progress.percent}
            target={progress.effective_target}
          />
          <ContinueButton
            next={progress.next}
            nodes={path.nodes}
            target={progress.effective_target}
            onOpen={(slug, depth) => {
              if (depth) void navigate(topicPath(path.slug, slug, depth));
              else params.selectTopic(slug);
            }}
            onRaiseTarget={(depth) => {
              saveTarget.mutate(depth);
            }}
          />
        </div>
      </section>
      {path.nodes.length === 0 ? (
        <EmptyState
          illustration="trail"
          title={t("roadmap-map:empty.title")}
          body={t("roadmap-map:empty.body")}
        />
      ) : (
        <div className={styles.stage}>
          <section className={styles.map}>
            <div className={styles.toolbar}>
              <ViewTabs value={params.view} onChange={params.setView} />
              <MapLegend />
            </div>
            <div
              id="map-panel"
              role="tabpanel"
              aria-labelledby={`view-tab-${params.view}`}
            >
              {params.view === "map" ? (
                <MapView
                  pathSlug={path.slug}
                  phone={phone}
                  nodes={path.nodes}
                  selected={selected}
                  onSelect={params.selectTopic}
                  nodeStates={states}
                  completedDepths={completedDepths}
                />
              ) : (
                <NodeList
                  nodes={path.nodes}
                  selected={selected}
                  onSelect={params.selectTopic}
                  nodeStates={states}
                />
              )}
            </div>
          </section>
          {selectedNode ? (
            <TopicPanel
              path={path}
              node={selectedNode}
              state={states.get(selectedNode.slug)}
              depth={progress.effective_target}
              onSelect={params.selectTopic}
              onClose={params.closeTopic}
              student={(detail) =>
                studentPanel(
                  {
                    node: selectedNode,
                    progress,
                    unlocking,
                    t,
                    lang,
                    onChosen: (slug) => {
                      params.selectTopic(slug);
                    },
                  },
                  detail,
                )
              }
            />
          ) : null}
        </div>
      )}
      {unknownTopic ? <TopicMissing /> : null}
    </>
  );
}
