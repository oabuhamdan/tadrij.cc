/** O01 Path owner overview: greeting and period, what needs attention, key numbers, path health, stalled students, next session. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { usePageTitle } from "../../app/shell";
import { ErrorState } from "../../design-system";
import { ShareKit } from "../share/ShareKit";
import { OwnerPanelPage } from "../owner-panel/OwnerPanelPage";
import { AtRiskList } from "./AtRiskList";
import { AttentionPanel } from "./AttentionPanel";
import { KpiCards } from "./KpiCards";
import { NextSession } from "./NextSession";
import { OverviewHeader } from "./OverviewHeader";
import styles from "./OverviewPage.module.css";
import { OverviewSkeleton } from "./OverviewSkeleton";
import { PathHealth } from "./PathHealth";
import { DEFAULT_PERIOD, periodParam, useOverview, type OverviewDays } from "./useOverview";

function OverviewFor({ slug }: { slug: string }) {
  const { t } = useTranslation("owner-overview");
  const [params, setParams] = useSearchParams();
  const days = periodParam(params.get("days"));
  const query = useOverview(slug, days);

  function choosePeriod(next: OverviewDays): void {
    const copy = new URLSearchParams(params);
    if (next === DEFAULT_PERIOD) copy.delete("days");
    else copy.set("days", String(next));
    setParams(copy, { replace: true });
  }

  function chooseStop(stop: string): void {
    const copy = new URLSearchParams(params);
    copy.set("stop", stop);
    setParams(copy, { replace: true, preventScrollReset: true });
  }

  const data = query.data;
  return (
    <div className={styles.page}>
      <OverviewHeader path={data?.path ?? null} days={days} onDays={choosePeriod} />
      {data ? <ShareKit path={data.path} /> : null}
      {query.isPending ? <OverviewSkeleton /> : null}
      {query.isError && !data ? (
        <ErrorState title={t("overview.error.title")} body={t("overview.error.body")} onRetry={() => void query.refetch()} />
      ) : null}
      {data ? (
        <div aria-busy={query.isPlaceholderData} className={query.isPlaceholderData ? styles.stale : styles.sections}>
          <AttentionPanel slug={slug} attention={data.attention} atRisk={data.at_risk.items} noStudents={data.kpis.students.value === 0} />
          <KpiCards kpis={data.kpis} />
          <PathHealth slug={slug} stops={data.health} selected={params.get("stop")} onSelect={chooseStop} />
          <div className={styles.row}>
            <AtRiskList slug={slug} atRisk={data.at_risk} />
            <NextSession slug={slug} session={data.next_session} ended={data.recent_ended_without_recording} />
          </div>
        </div>
      ) : null}
    </div>
  );
}

export function OverviewPage() {
  const { t } = useTranslation("owner-overview");
  usePageTitle(t("overview.title"));
  return (
    <OwnerPanelPage active="overview" back={{ to: "/", label: t("overview.back") }} crumb={t("overview.title")}>
      {(slug) => <OverviewFor key={slug} slug={slug} />}
    </OwnerPanelPage>
  );
}
