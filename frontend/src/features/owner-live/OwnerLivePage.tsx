/** O05 My live sessions: schedule a session of the chosen path and see, edit and cancel its sessions. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { PANEL_PATHS, usePageTitle } from "../../app/shell";
import {
  Alert,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
} from "../../design-system";
import { OwnerPanelPage } from "../owner-panel/OwnerPanelPage";
import styles from "./OwnerLivePage.module.css";
import { ScheduleForm } from "./ScheduleForm";
import { emptyForm, scheduleBody } from "./scheduleForm";
import { SessionRow } from "./SessionRow";
import { submitErrors } from "./submitErrors";
import {
  useOwnerSessions,
  useScheduleOptions,
  useScheduleSession,
  type TopicOption,
} from "./useOwnerLive";

const NO_TOPICS: readonly TopicOption[] = [];

/** The "schedule a new session" card; it resets and says so once the session is saved. */
function ScheduleCard({
  slug,
  topics,
}: {
  slug: string;
  topics: readonly TopicOption[];
}) {
  const { t } = useTranslation("owner-live");
  const schedule = useScheduleSession(slug);
  // A new key remounts the form with empty values after a successful schedule.
  const [formKey, setFormKey] = useState(0);
  const [done, setDone] = useState(false);
  const errors = schedule.isError ? submitErrors(schedule.error) : null;
  const noOwner = errors?.general === "owner-live:errors.path_has_no_owner";
  return (
    <section className={styles.card} aria-labelledby="owner-live-form">
      <h2 id="owner-live-form" className={styles.heading}>
        {t("form.heading")}
      </h2>
      {noOwner ? (
        <Alert tone="error" title={t("form.noOwner")} />
      ) : (
        <ScheduleForm
          key={formKey}
          initial={emptyForm()}
          topics={topics}
          submitLabel={t("form.submit")}
          pendingLabel={t("form.submitting")}
          pending={schedule.isPending}
          errors={errors}
          onSubmit={(values) => {
            setDone(false);
            schedule.mutate(scheduleBody(values), {
              onSuccess: () => {
                setDone(true);
                setFormKey((key) => key + 1);
              },
            });
          }}
        />
      )}
      <p role="status" className={styles.done}>
        {done ? `✓ ${t("form.scheduled")}` : ""}
      </p>
    </section>
  );
}

/** The path's sessions: loading, error with retry, empty, or the rows with "Show more". */
function SessionList({
  slug,
  topics,
}: {
  slug: string;
  topics: readonly TopicOption[];
}) {
  const { t } = useTranslation("owner-live");
  const sessions = useOwnerSessions(slug);
  if (sessions.isPending) return <LoadingState label={t("list.loading")} />;
  if (sessions.isError) {
    return (
      <ErrorState
        title={t("list.error.title")}
        body={t("list.error.body")}
        onRetry={() => void sessions.refetch()}
      />
    );
  }
  const rows = sessions.data.pages.flatMap((page) => page.items);
  if (rows.length === 0)
    return (
      <EmptyState title={t("list.empty.title")} body={t("list.empty.body")} />
    );
  return (
    <section className={styles.card} aria-labelledby="owner-live-list">
      <h2 id="owner-live-list" className={styles.heading}>
        {t("list.heading")}
      </h2>
      <ul className={styles.list}>
        {rows.map((session) => (
          <SessionRow
            key={session.slug}
            slug={slug}
            session={session}
            topics={topics}
          />
        ))}
      </ul>
      {sessions.hasNextPage ? (
        <Button
          size="md"
          variant="secondary"
          disabled={sessions.isFetchingNextPage}
          onClick={() => void sessions.fetchNextPage()}
        >
          {t("list.more")}
        </Button>
      ) : null}
    </section>
  );
}

/** The page body for one chosen path. */
function OwnerLiveFor({ slug }: { slug: string }) {
  const { t } = useTranslation("owner-live");
  const options = useScheduleOptions(slug);
  const topics = options.data?.topics ?? NO_TOPICS;
  return (
    <div className={styles.page}>
      <header className={styles.head}>
        <h1 className={styles.title}>{t("title")}</h1>
        <p className={styles.subtitle}>{t("subtitle")}</p>
      </header>
      <ScheduleCard slug={slug} topics={topics} />
      <SessionList slug={slug} topics={topics} />
    </div>
  );
}

/** Route component of `/owner/live`. */
export function OwnerLivePage() {
  const { t } = useTranslation("owner-live");
  usePageTitle(t("title"));
  return (
    <OwnerPanelPage
      active="live"
      back={{ to: PANEL_PATHS.owner.overview, label: t("back") }}
      crumb={t("title")}
    >
      {(slug) => <OwnerLiveFor key={slug} slug={slug} />}
    </OwnerPanelPage>
  );
}
