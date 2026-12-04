/**
 * S02: the student's dashboard `/dashboard` in the student panel: greeting, the Continue card with
 * its stop strip, "My paths", the next registered session and the "Go deeper" suggestion,
 * and the weekly-goal card.
 */
import { useTranslation } from "react-i18next";
import {
  PanelLayout,
  PUBLIC_PATHS,
  usePageTitle,
  useViewer,
} from "../../app/shell";
import { ButtonLink, EmptyState, ErrorState, LoadingState } from "../../design-system";
import { useStudentBadges } from "../my-live/useStudentBadges";
import { useSiteSections } from "../site-sections/useSiteSections";
import { ContinueCard } from "./ContinueCard";
import styles from "./DashboardPage.module.css";
import { GoDeeperCard } from "./GoDeeperCard";
import { GreetingTitle } from "./GreetingTitle";
import { MyPathsCard } from "./MyPathsCard";
import { NextSessionCard } from "./NextSessionCard";
import { useDashboard } from "./useDashboard";
import { WeeklyGoalCard } from "./WeeklyGoalCard";

export function DashboardPage() {
  const { t } = useTranslation();
  const { isVisible } = useSiteSections();
  const { viewer } = useViewer();
  const query = useDashboard(viewer?.panels.includes("student") ?? false);
  const badges = useStudentBadges();
  usePageTitle(t("dashboard:crumb"));
  const data = query.data;

  return (
    <PanelLayout
      panel="student"
      active="overview"
      back={{ to: "/", label: t("dashboard:back") }}
      crumb={t("dashboard:crumb")}
      badges={badges}
    >
      {query.isError ? (
        <ErrorState
          title={t("dashboard:error.title")}
          body={t("dashboard:error.body")}
          onRetry={() => void query.refetch()}
        />
      ) : !data ? (
        <LoadingState label={t("dashboard:loading")} />
      ) : (
        <div className={styles.page}>
          <GreetingTitle displayName={viewer?.display_name ?? ""} focus={data.focus} />
          {data.focus ? (
            <ContinueCard focus={data.focus} />
          ) : (
            <EmptyState
              illustration="trail"
              title={t("dashboard:empty.title")}
              body={t("dashboard:empty.body")}
              primaryAction={<ButtonLink to={PUBLIC_PATHS.roadmaps}>{t("dashboard:empty.action")}</ButtonLink>}
            />
          )}
          <div className={styles.row}>
            <WeeklyGoalCard weekly={data.weekly} />
            {data.paths.length > 0 ? <MyPathsCard rows={data.paths} /> : null}
          </div>
          <div className={styles.row}>
            {isVisible("live") ? <NextSessionCard session={data.next_session} /> : null}
            {data.deeper ? <GoDeeperCard deeper={data.deeper} /> : null}
          </div>
        </div>
      )}
    </PanelLayout>
  );
}
