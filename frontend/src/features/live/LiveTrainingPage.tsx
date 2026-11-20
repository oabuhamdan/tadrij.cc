/** The public Live Training page (P06): next session hero, Upcoming / Recordings tabs, path chips and the timeline. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import {
  HOME_PATH,
  PUBLIC_PATHS,
  SiteLayout,
  usePageTitle,
} from "../../app/shell";
import {
  Button,
  ButtonLink,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { NextSessionHero } from "./NextSessionHero";
import styles from "./LiveTrainingPage.module.css";
import { PathFilter } from "./PathFilter";
import { PANEL_ID, SessionTabs } from "./SessionTabs";
import { SessionTimeline } from "./SessionTimeline";
import {
  useLivePaths,
  useLiveSessions,
  useNextSession,
  type SessionWhen,
} from "./useLiveSessions";

export function LiveTrainingPage() {
  const { t } = useTranslation();
  usePageTitle(t("live:pageTitle"));
  const [params, setParams] = useSearchParams();
  const when: SessionWhen = params.get("tab") === "past" ? "past" : "upcoming";
  const path = params.get("path") || undefined;
  const update = (next: { when?: SessionWhen; path?: string | undefined }) => {
    const nextWhen = next.when ?? when;
    const nextPath = "path" in next ? next.path : path;
    const query: Record<string, string> = {};
    if (nextWhen === "past") query.tab = "past";
    if (nextPath) query.path = nextPath;
    setParams(query, { replace: true });
  };
  const next = useNextSession();

  return (
    <SiteLayout
      active="live"
      back={{ to: HOME_PATH, label: t("app:back.home") }}
      crumb={t("live:crumb")}
    >
      <div className={styles.page}>
        <div className={styles.intro}>
          <div className={styles.copy}>
            <h1 className={styles.title}>{t("live:heading")}</h1>
            <p className={styles.lead}>{t("live:intro")}</p>
          </div>
          <ButtonLink to={PUBLIC_PATHS.calendar} variant="secondary" size="md">
            {t("live:seeCalendar")}
          </ButtonLink>
        </div>
        {next.session ? <NextSessionHero session={next.session} /> : null}
        <div className={styles.controls}>
          <SessionTabs
            value={when}
            onChange={(tab) => {
              update({ when: tab });
            }}
          />
          <PathFilter
            value={path}
            onChange={(slug) => {
              update({ path: slug });
            }}
          />
        </div>
        <div role="tabpanel" id={PANEL_ID} aria-labelledby={`live-tab-${when}`}>
          <Timeline
            when={when}
            path={path}
            onShowAll={() => {
              update({ path: undefined });
            }}
          />
        </div>
      </div>
    </SiteLayout>
  );
}

interface TimelineProps {
  when: SessionWhen;
  path: string | undefined;
  onShowAll: () => void;
}

/** The sessions of the chosen tab and path, with their loading, error and empty states. */
function Timeline({ when, path, onShowAll }: TimelineProps) {
  const { t } = useTranslation();
  const query = useLiveSessions({ when, path });
  const paths = useLivePaths().data ?? [];

  if (query.isPending) return <LoadingState label={t("live:loading")} />;
  if (query.isError) {
    return (
      <ErrorState
        title={t("live:error.title")}
        body={t("live:error.body")}
        onRetry={() => void query.refetch()}
      />
    );
  }
  if (query.data.items.length === 0) {
    return (
      <EmptyState
        illustration="trail"
        title={t(`live:empty.${when}.title`)}
        body={t(`live:empty.${when}.body`)}
        primaryAction={
          path ? (
            <Button onClick={onShowAll}>{t("live:empty.showAll")}</Button>
          ) : undefined
        }
      />
    );
  }
  return (
    <SessionTimeline
      sessions={query.data.items}
      paths={paths}
      recordings={when === "past"}
    />
  );
}
