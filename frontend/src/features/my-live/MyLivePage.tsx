/**
 * S05: the student's live sessions `/my/live` in the student panel: sessions registered for
 * (join, add to calendar, details) and recordings of ended ones, each with its own states.
 */
import { useTranslation } from "react-i18next";
import {
  PanelLayout,
  PANEL_PATHS,
  PUBLIC_PATHS,
  useViewer,
  usePageTitle,
} from "../../app/shell";
import { ButtonLink } from "../../design-system";
import { LiveSection } from "./LiveSection";
import styles from "./MyLivePage.module.css";
import { RecordingRow } from "./RecordingRow";
import { SessionCard } from "./SessionCard";
import { useMyRecordings, useMyRegistrations } from "./useMyLive";
import { useStudentBadges } from "./useStudentBadges";

export function MyLivePage() {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const isStudent = viewer?.panels.includes("student") ?? false;
  const registrations = useMyRegistrations(isStudent);
  const recordings = useMyRecordings(isStudent);
  const badges = useStudentBadges();
  usePageTitle(t("my-live:title"));

  return (
    <PanelLayout
      panel="student"
      active="live"
      back={{ to: PANEL_PATHS.student.overview, label: t("my-live:back") }}
      crumb={t("my-live:title")}
      badges={badges}
    >
      <div className={styles.page}>
        <div className={styles.head}>
          <div className={styles.heading}>
            <h1 className={styles.title}>{t("my-live:title")}</h1>
            <p className={styles.intro}>{t("my-live:intro")}</p>
          </div>
          <ButtonLink variant="secondary" to={PUBLIC_PATHS.calendar}>
            {t("my-live:calendar")}
          </ButtonLink>
        </div>
        <LiveSection
          name="registered"
          query={registrations}
          renderItem={(session) => (
            <SessionCard key={session.slug} session={session} />
          )}
          action={
            <ButtonLink to={PUBLIC_PATHS.live}>
              {t("my-live:browse")}
            </ButtonLink>
          }
        />
        <LiveSection
          name="recordings"
          query={recordings}
          renderItem={(session) => (
            <RecordingRow key={session.slug} session={session} />
          )}
          action={
            <ButtonLink to={PUBLIC_PATHS.live}>
              {t("my-live:browse")}
            </ButtonLink>
          }
        />
      </div>
    </PanelLayout>
  );
}
