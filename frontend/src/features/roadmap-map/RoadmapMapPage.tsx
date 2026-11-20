/** P03 for a visitor: header, depth try-out, sign-up invitation, and the map or list of nodes. The topic panel and zoom are other features. */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import {
  SiteLayout,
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
import { useLocalized } from "../../i18n/localized";
import { DepthTryOut } from "./DepthTryOut";
import type { PathMapData } from "./mapTypes";
import { MapLegend } from "./MapLegend";
import { MapView } from "./MapView";
import { NodeList } from "./NodeList";
import { PathHeader } from "./PathHeader";
import styles from "./RoadmapMapPage.module.css";
import { SignUpBanner } from "./SignUpBanner";
import { TopicMissing, TopicPanel } from "./TopicPanel";
import { useMapParams } from "./useMapParams";
import { isPathNotFound, useRoadmapMap } from "./useRoadmapMap";
import { ViewTabs } from "./ViewTabs";

export function RoadmapMapPage() {
  const { t } = useTranslation();
  const { slug = "" } = useParams();
  const query = useRoadmapMap(slug);
  const title = useLocalized(query.data?.title ?? { ar: "", en: "" });
  usePageTitle(query.data ? title : undefined);

  return (
    <SiteLayout
      active="roadmaps"
      back={{ to: PUBLIC_PATHS.roadmaps, label: t("roadmap-map:backLabel") }}
      crumb={query.data ? title : undefined}
    >
      <div className={styles.page}>
        <PageBody query={query} />
      </div>
    </SiteLayout>
  );
}

function PageBody({ query }: { query: ReturnType<typeof useRoadmapMap> }) {
  const { t } = useTranslation();
  if (query.isPending) return <LoadingState label={t("roadmap-map:loading")} />;
  if (query.isError) {
    if (isPathNotFound(query.error)) {
      return (
        <EmptyState
          headingLevel={1}
          title={t("roadmap-map:notFound.title")}
          body={t("roadmap-map:notFound.body")}
          primaryAction={
            <ButtonLink to={PUBLIC_PATHS.roadmaps}>
              {t("roadmap-map:notFound.link")}
            </ButtonLink>
          }
        />
      );
    }
    return (
      <ErrorState
        title={t("roadmap-map:error.title")}
        body={t("roadmap-map:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  return <LoadedMap path={query.data} />;
}

function LoadedMap({ path }: { path: PathMapData }) {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const params = useMapParams();
  const selectedNode = path.nodes.find((node) => node.slug === params.topic);
  const selected = selectedNode?.slug ?? null;
  const unknownTopic = params.topic !== null && !selectedNode;

  return (
    <>
      <PathHeader path={path} />
      <section className={styles.depth}>
        <DepthTryOut
          hours={path.hours}
          depth={params.depth}
          onChange={params.setDepth}
        />
        {viewer ? null : <SignUpBanner />}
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
                  nodes={path.nodes}
                  selected={selected}
                  onSelect={params.selectTopic}
                />
              ) : (
                <NodeList
                  nodes={path.nodes}
                  selected={selected}
                  onSelect={params.selectTopic}
                />
              )}
            </div>
          </section>
          {selectedNode ? (
            <TopicPanel
              path={path}
              node={selectedNode}
              tryOut={params.depth}
              level={params.level}
              onSelect={params.selectTopic}
              onLevel={params.setLevel}
              onClose={params.closeTopic}
            />
          ) : null}
        </div>
      )}
      {unknownTopic ? <TopicMissing /> : null}
    </>
  );
}
