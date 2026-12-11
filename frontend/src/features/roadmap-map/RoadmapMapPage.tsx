/** P03 for a visitor: header, depth try-out (a chip on a phone), sign-up invitation, and the zoomable map or list of nodes with the topic panel. */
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
import { PathMissingArabic } from "../missing-arabic/PathMissingArabic";
import { useMissingArabic } from "../missing-arabic/useMissingArabic";
import { useSiteSections } from "../site-sections/useSiteSections";
import { DepthChip } from "./DepthChip";
import { DepthTryOut } from "./DepthTryOut";
import { depthNumber, nodesAtDepth, pathWithNodes } from "./depthView";
import type { PathMapData } from "./mapTypes";
import { MapLegend } from "./MapLegend";
import { MapView } from "./MapView";
import { NodeList } from "./NodeList";
import { PathAbout } from "./PathAbout";
import { PathHeader } from "./PathHeader";
import styles from "./RoadmapMapPage.module.css";
import { SignUpBanner } from "./SignUpBanner";
import { TopicMissing, TopicPanel } from "./TopicPanel";
import { useMapParams } from "./useMapParams";
import { usePhone } from "./usePhone";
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

function LoadedMap({ path: fullPath }: { path: PathMapData }) {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const params = useMapParams();
  const phone = usePhone();
  const { isVisible } = useSiteSections();
  const missing = useMissingArabic(fullPath.slug, isVisible("missing-arabic"));
  const missingCount = isVisible("missing-arabic") ? (missing.data?.pages[0]?.total ?? 0) : 0;
  const view = params.view === "missing" && missingCount === 0 ? "map" : params.view;
  // depth-maps: the map at the try-out depth (hidden topics dropped, trail and places of that depth).
  const path = pathWithNodes(
    fullPath,
    nodesAtDepth(fullPath.nodes, depthNumber(params.depth)),
  );
  const selectedNode = path.nodes.find((node) => node.slug === params.topic);
  const selected = selectedNode?.slug ?? null;
  // A topic that only appears at a deeper depth is a real topic: no panel, but not "missing".
  const unknownTopic =
    params.topic !== null &&
    !fullPath.nodes.some((node) => node.slug === params.topic);

  return (
    <>
      <PathHeader path={path} compact={phone} />
      {phone ? null : (
        <section className={styles.depth}>
          <DepthTryOut
            hours={path.hours}
            depth={params.depth}
            onChange={params.setDepth}
          />
          {viewer ? null : <SignUpBanner />}
        </section>
      )}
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
              <ViewTabs value={view} onChange={params.setView} missingCount={phone && view !== "missing" ? 0 : missingCount} />
              {phone ? (
                <DepthChip
                  hours={path.hours}
                  depth={params.depth}
                  onChange={params.setDepth}
                />
              ) : (
                <MapLegend />
              )}
            </div>
            <div
              id="map-panel"
              role="tabpanel"
              aria-labelledby={`view-tab-${view}`}
            >
              {view === "missing" ? (
                <PathMissingArabic query={missing} />
              ) : view === "map" ? (
                <MapView
                  pathSlug={path.slug}
                  phone={phone}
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
              depth={params.depth}
              onSelect={params.selectTopic}
              onClose={params.closeTopic}
            />
          ) : null}
        </div>
      )}
      {phone ? (
        <PathAbout
          path={path}
          signedIn={viewer !== null}
          missingCount={missingCount}
          onOpenMissing={() => {
            params.setView("missing");
            document.getElementById("map-panel")?.scrollIntoView({ block: "start" });
          }}
        />
      ) : null}
      {unknownTopic ? <TopicMissing /> : null}
    </>
  );
}
