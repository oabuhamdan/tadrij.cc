/**
 * P13 Path contributions (`/roadmaps/:slug/contributions`, public): hero with the path's real
 * numbers, how it works, topic filter (`?topic=`), the accepted contributions with "Show more",
 * top contributors and what the owner accepts.
 */
import { useTranslation } from "react-i18next";
import { useParams, useSearchParams } from "react-router";
import { PUBLIC_PATHS, roadmapPath, SiteLayout, useViewer, usePageTitle } from "../../app/shell";
import { Button, ButtonLink, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { isPathNotFound, useRoadmapMap } from "../roadmap-map/useRoadmapMap";
import { ContributionCard } from "./ContributionCard";
import { OwnerAccepts, TopContributors } from "./ContributionSidebar";
import { ContributionsHero } from "./ContributionsHero";
import { HowItWorks } from "./HowItWorks";
import styles from "./PathContributionsPage.module.css";
import { TopicFilter } from "./TopicFilter";
import { communityKey, useCommunity } from "./useCommunity";
import { usePathOverview, type PathOverviewData } from "./usePathOverview";
import { useUsefulVote } from "./useUsefulVote";

export function PathContributionsPage() {
  const { t } = useTranslation("contributions");
  const { slug = "" } = useParams();
  const map = useRoadmapMap(slug);
  const overview = usePathOverview(slug);
  const pathTitle = useLocalized(map.data?.title ?? { ar: "", en: "" });
  usePageTitle(map.data ? t("page.title", { path: pathTitle }) : undefined);

  return (
    <SiteLayout
      active="roadmaps"
      back={{ to: roadmapPath(slug), label: map.data ? pathTitle : t("page.backFallback") }}
      crumb={t("page.crumb")}
    >
      {map.isPending || overview.isPending ? (
        <LoadingState label={t("page.loading")} />
      ) : isPathNotFound(map.error) || isPathNotFound(overview.error) ? (
        <EmptyState
          headingLevel={1}
          title={t("roadmap-map:notFound.title")}
          body={t("roadmap-map:notFound.body")}
          primaryAction={<ButtonLink to={PUBLIC_PATHS.roadmaps}>{t("roadmap-map:notFound.link")}</ButtonLink>}
        />
      ) : map.isError || overview.isError ? (
        <ErrorState
          title={t("page.error.title")}
          body={t("page.error.body")}
          onRetry={() => {
            void map.refetch();
            void overview.refetch();
          }}
        />
      ) : (
        <PageBody slug={slug} pathTitle={pathTitle} overview={overview.data} />
      )}
    </SiteLayout>
  );
}

interface PageBodyProps {
  slug: string;
  pathTitle: string;
  overview: PathOverviewData;
}

function PageBody({ slug, pathTitle, overview }: PageBodyProps) {
  const { t } = useTranslation("contributions");
  const { viewer } = useViewer();
  const signedIn = viewer !== null;
  const [params, setParams] = useSearchParams();
  const asked = params.get("topic");
  const topic = overview.topics.some((candidate) => candidate.slug === asked) ? asked : null;
  const list = useCommunity(slug, topic, null, signedIn);
  const vote = useUsefulVote(communityKey(slug, topic, null, signedIn));
  const items = list.data?.pages.flatMap((page) => page.items) ?? [];
  const ownerName = useLocalized(overview.owner_name ?? { ar: "", en: "" });

  return (
    <>
      <ContributionsHero pathSlug={slug} pathTitle={pathTitle} stats={overview.stats} />
      <div className={styles.page}>
        <HowItWorks />
        <div className={styles.columns}>
          <div className={styles.main}>
            <TopicFilter
              topics={overview.topics}
              selected={topic}
              onSelect={(next) => {
                setParams(next === null ? {} : { topic: next }, { replace: true });
              }}
            />
            {list.isPending ? (
              <LoadingState label={t("page.listLoading")} />
            ) : list.isError ? (
              <ErrorState
                title={t("page.listError.title")}
                body={t("page.listError.body")}
                onRetry={() => void list.refetch()}
              />
            ) : items.length === 0 ? (
              <EmptyState title={t("page.empty.title")} body={t("page.empty.body")} />
            ) : (
              <ul className={styles.grid}>
                {items.map((contribution) => (
                  <li key={contribution.id} className={styles.cell}>
                    <ContributionCard
                      contribution={contribution}
                      ownerName={overview.owner_name ? ownerName : null}
                      signedIn={signedIn}
                      onToggle={(on) => {
                        vote.mutate({ id: contribution.id, on });
                      }}
                    />
                  </li>
                ))}
              </ul>
            )}
            {vote.isError ? <p role="alert">{t("useful.failed")}</p> : null}
            {list.hasNextPage ? (
              <Button
                variant="secondary"
                size="md"
                disabled={list.isFetchingNextPage}
                onClick={() => void list.fetchNextPage()}
              >
                {list.isFetchingNextPage ? t("community.loadingMore") : t("community.showMore")}
              </Button>
            ) : null}
          </div>
          <aside className={styles.side}>
            <TopContributors people={overview.top_contributors} />
            <OwnerAccepts />
          </aside>
        </div>
      </div>
    </>
  );
}
