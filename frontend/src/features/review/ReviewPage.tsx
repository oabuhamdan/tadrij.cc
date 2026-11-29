/**
 * O06 Review contributions (owner panel): the header with the day's progress, the queue with its
 * three tabs and the open suggestion's detail. `?tab=waiting|snoozed|done`, `?open=<id>` and
 * `?path=` live in the address. Only waiting suggestions open (design O06).
 */
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PANEL_PATHS, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState } from "../../design-system";
import { OwnerPanelPage } from "../owner-panel/OwnerPanelPage";
import { AllDone } from "./AllDone";
import { QueuePanel } from "./QueuePanel";
import { ReviewDetail } from "./ReviewDetail";
import { ReviewHeader } from "./ReviewHeader";
import styles from "./ReviewPage.module.css";
import { parseQueueTab, type QueueTab, type ReviewItem } from "./reviewTypes";
import { moveSelection, openItem } from "./selection";
import { useReviewQueue } from "./useReviewQueue";
import { useDecisionFlow } from "./useDecisionFlow";
import { useReviewShortcuts } from "./useReviewShortcuts";
import { useSelectionKeys } from "./useSelectionKeys";

interface ReviewForProps {
  slug: string;
  /** Tells the page the waiting count for the menu badge. */
  onWaiting: (count: number) => void;
}

function ReviewFor({ slug, onWaiting }: ReviewForProps) {
  const { t } = useTranslation("review");
  const [params, setParams] = useSearchParams();
  const tab = parseQueueTab(params.get("tab"));
  const waitingQueue = useReviewQueue(slug, "waiting");
  const tabQueue = useReviewQueue(slug, tab);
  const latest = waitingQueue.data?.pages.at(-1);
  const waiting = waitingQueue.data?.pages.flatMap((page) => page.items) ?? [];
  const current = openItem(waiting, params.get("open"));
  const waitingCount = latest?.counts.waiting;

  useEffect(() => {
    if (waitingCount !== undefined) onWaiting(waitingCount);
  }, [waitingCount, onWaiting]);

  function update(change: (next: URLSearchParams) => void): void {
    const next = new URLSearchParams(params);
    change(next);
    setParams(next, { replace: true });
  }

  function selectTab(next: QueueTab): void {
    update((copy) => {
      if (next === "waiting") copy.delete("tab");
      else copy.set("tab", next);
    });
  }

  function open(item: ReviewItem): void {
    update((copy) => {
      copy.set("open", String(item.id));
    });
  }

  const flow = useDecisionFlow({
    slug,
    current,
    waiting,
    onOpen: (id) => {
      update((copy) => {
        copy.set("open", String(id));
      });
    },
  });
  useReviewShortcuts(flow.press);

  useSelectionKeys((step) => {
    const target = moveSelection(waiting, current, step);
    if (target) open(target);
  });

  if (waitingQueue.isPending) return <LoadingState label={t("loading")} />;
  if (!latest) {
    return <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void waitingQueue.refetch()} />;
  }

  return (
    <div className={styles.page}>
      <ReviewHeader
        waiting={latest.counts.waiting}
        decidedToday={latest.decided_today}
        reviewDays={latest.review_days}
        targetDays={latest.target_review_days}
      />
      <div className={styles.body}>
        <QueuePanel tab={tab} counts={latest.counts} list={tabQueue} currentId={current?.id ?? null} onTab={selectTab} onOpen={open} />
        {current ? <ReviewDetail item={current} flow={flow} /> : <AllDone slug={slug} />}
      </div>
    </div>
  );
}

export function ReviewPage() {
  const { t } = useTranslation("review");
  usePageTitle(t("title"));
  const [waiting, setWaiting] = useState(0);
  return (
    <OwnerPanelPage
      active="contrib"
      back={{ to: PANEL_PATHS.owner.overview, label: t("back") }}
      crumb={t("crumb")}
      badges={{ contrib: waiting }}
    >
      {(slug) => <ReviewFor key={slug} slug={slug} onWaiting={setWaiting} />}
    </OwnerPanelPage>
  );
}
