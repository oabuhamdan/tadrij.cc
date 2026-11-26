/** Control panel statistics (A01): greeting, period, key numbers, daily chart, people, path health, decisions. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import { ErrorState } from "../../design-system";
import { DailyChart } from "./DailyChart";
import { DecisionCard } from "./DecisionCard";
import { KpiCards } from "./KpiCards";
import { OverviewHeader } from "./OverviewHeader";
import { OverviewSkeleton } from "./OverviewSkeleton";
import { PathHealth } from "./PathHealth";
import { PeopleBars } from "./PeopleBars";
import styles from "./OverviewPage.module.css";
import { DEFAULT_PERIOD, OVERVIEW_PERIODS, useOverview, type OverviewDays } from "./useOverview";

/** The `?days=` value, or 30 when missing or not one of the three periods. */
function periodParam(value: string | null): OverviewDays {
  return OVERVIEW_PERIODS.find((days) => String(days) === value) ?? DEFAULT_PERIOD;
}

export function OverviewPage() {
  const { t } = useTranslation();
  usePageTitle(t("admin-users:overview.title"));
  const { viewer } = useViewer();
  const [params, setParams] = useSearchParams();
  const days = periodParam(params.get("days"));
  // The request waits for the viewer to be a known admin: a visitor or student only sees the panel guard.
  const query = useOverview(days, viewer?.panels.includes("admin") ?? false);
  const waiting = query.data?.attention.courses_in_review ?? 0;

  const choosePeriod = (next: OverviewDays) => {
    setParams(next === DEFAULT_PERIOD ? {} : { days: String(next) }, { replace: true });
  };

  return (
    <PanelLayout
      panel="admin"
      active="overview"
      back={{ to: "/", label: t("admin-users:overview.back") }}
      crumb={t("admin-users:overview.title")}
      badges={{ content: waiting }}
    >
      <div className={styles.page}>
        <OverviewHeader days={days} onDays={choosePeriod} waiting={query.data ? waiting : null} name={viewer?.display_name ?? ""} />
        {query.isPending ? <OverviewSkeleton /> : null}
        {query.isError && !query.data ? (
          <ErrorState
            title={t("admin-users:overview.error.title")}
            body={t("admin-users:overview.error.body")}
            onRetry={() => void query.refetch()}
          />
        ) : null}
        {query.data ? (
          <div aria-busy={query.isPlaceholderData} className={query.isPlaceholderData ? styles.stale : styles.sections}>
            <KpiCards kpis={query.data.kpis} />
            <div className={styles.row}>
              <DailyChart days={query.data.days} daily={query.data.daily} />
              <PeopleBars people={query.data.people} />
            </div>
            <PathHealth paths={query.data.paths} />
            <DecisionCard coursesInReview={query.data.attention.courses_in_review} />
          </div>
        ) : null}
      </div>
    </PanelLayout>
  );
}
