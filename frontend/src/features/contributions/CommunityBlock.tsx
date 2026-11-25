/**
 * "From the community" in the topic panel (design `RoadmapMap` block "من المجتمع", P03/S03):
 * accepted contributions of the open level with useful votes. Loading, error and empty states
 * stay inside the block. `action` is the slot for the contribute button/form of a signed-in student.
 */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { Button, ButtonLink, ErrorState, type Depth } from "../../design-system";
import { useViewer } from "../../app/shell";
import { ContributionRow } from "./ContributionRow";
import styles from "./CommunityBlock.module.css";
import { communityKey, useCommunity } from "./useCommunity";
import { useAccountHref } from "./useAccountHref";
import { useUsefulVote } from "./useUsefulVote";

interface CommunityBlockProps {
  pathSlug: string;
  topicSlug: string;
  depth: Depth;
  action?: ReactNode;
}

export function CommunityBlock({ pathSlug, topicSlug, depth, action }: CommunityBlockProps) {
  const { t } = useTranslation("contributions");
  const { viewer } = useViewer();
  const signedIn = viewer !== null;
  const signUpHref = useAccountHref("signUp");
  const query = useCommunity(pathSlug, topicSlug, depth, signedIn);
  const vote = useUsefulVote(communityKey(pathSlug, topicSlug, depth, signedIn));
  const items = query.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <section className={styles.block} aria-labelledby="community-title">
      <div className={styles.head}>
        <h3 id="community-title" className={styles.title}>
          {t("community.title")}
        </h3>
        <Link to={`/roadmaps/${pathSlug}/contributions`} className={styles.all}>
          {t("community.allLink")}
        </Link>
      </div>
      {query.isPending ? (
        <p role="status" aria-busy="true" className={styles.note}>
          {t("community.loading")}
        </p>
      ) : query.isError ? (
        <ErrorState
          headingLevel={3}
          title={t("community.error.title")}
          body={t("community.error.body")}
          onRetry={() => void query.refetch()}
        />
      ) : items.length === 0 ? (
        <p className={styles.note}>{t("community.empty")}</p>
      ) : (
        <ul className={styles.list}>
          {items.map((contribution) => (
            <ContributionRow
              key={contribution.id}
              contribution={contribution}
              signedIn={signedIn}
              onToggle={(on) => {
                vote.mutate({ id: contribution.id, on });
              }}
            />
          ))}
        </ul>
      )}
      {vote.isError ? (
        <p role="alert" className={styles.note}>
          {t("useful.failed")}
        </p>
      ) : null}
      {query.hasNextPage ? (
        <Button
          variant="secondary"
          size="md"
          disabled={query.isFetchingNextPage}
          onClick={() => void query.fetchNextPage()}
        >
          {query.isFetchingNextPage ? t("community.loadingMore") : t("community.showMore")}
        </Button>
      ) : null}
      {signedIn ? (
        action
      ) : (
        <ButtonLink to={signUpHref} variant="contribute" size="md">
          {t("community.signUp")}
        </ButtonLink>
      )}
    </section>
  );
}
