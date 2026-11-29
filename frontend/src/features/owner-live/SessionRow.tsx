/** One row of O05: title, "when · platform · registrations", status chip and the action that fits the status. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../design-system";
import { toDate } from "../../clock/clockSource";
import { formatDate, formatTime, useTimeZone } from "../../clock";
import { useLocalized } from "../../i18n/localized";
import { useLanguage } from "../../i18n/useLanguage";
import { CancelSessionDialog } from "./CancelSessionDialog";
import { EditSessionDialog } from "./EditSessionDialog";
import { RecordingDialog } from "./RecordingDialog";
import styles from "./SessionRow.module.css";
import type { OwnerSession, TopicOption } from "./useOwnerLive";

interface SessionRowProps {
  slug: string;
  session: OwnerSession;
  topics: readonly TopicOption[];
}

type Dialog = "edit" | "cancel" | "recording" | null;

/** The status chip: its string key and colour. */
function chipFor(session: OwnerSession): {
  key: string;
  tone: string | undefined;
} {
  if (session.status === "ended") {
    return session.has_recording
      ? { key: "chip.recorded", tone: styles.recorded }
      : { key: "chip.noRecording", tone: styles.needs };
  }
  return {
    key: session.status === "live" ? "chip.live" : "chip.upcoming",
    tone: styles.upcoming,
  };
}

/** "weekday · time · platform · registrations" (an ended session shows only the weekday). */
function useMeta(session: OwnerSession): string {
  const { t } = useTranslation("owner-live");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const start = toDate(Date.parse(session.starts_at));
  const when = formatDate(start, lang, zone, { weekday: "long" });
  if (session.status === "ended") return t("row.metaEnded", { when });
  const registrations =
    session.registrations === 0
      ? t("row.noRegistrations")
      : t("row.registrations", { count: session.registrations });
  return t("row.meta", {
    when,
    time: formatTime(start, lang, zone),
    platform: t(`platform.${session.platform}`),
    registrations,
  });
}

/** One session of the owner list, with its edit and cancel dialogs. */
export function SessionRow({ slug, session, topics }: SessionRowProps) {
  const { t } = useTranslation("owner-live");
  const title = useLocalized(session.title);
  const meta = useMeta(session);
  const [dialog, setDialog] = useState<Dialog>(null);
  const chip = chipFor(session);
  const ended = session.status === "ended";
  return (
    <li className={styles.row}>
      <span className={styles.text}>
        <strong className={styles.title} dir="auto">
          {title}
        </strong>
        <span className={styles.meta}>{meta}</span>
      </span>
      <span className={`${styles.chip} ${chip.tone}`}>{t(chip.key)}</span>
      {ended ? (
        <Button
          size="md"
          variant={session.has_recording ? "secondary" : "primary"}
          aria-label={t(
            session.has_recording
              ? "recording.replaceLabel"
              : "recording.addLabel",
            { title },
          )}
          onClick={() => {
            setDialog("recording");
          }}
        >
          {t(session.has_recording ? "recording.replace" : "recording.add")}
        </Button>
      ) : (
        <Button
          size="md"
          variant="secondary"
          aria-label={t("edit.label", { title })}
          onClick={() => {
            setDialog("edit");
          }}
        >
          {t("edit.action")}
        </Button>
      )}
      {dialog === "recording" ? (
        <RecordingDialog
          slug={slug}
          session={session}
          onClose={() => {
            setDialog(null);
          }}
        />
      ) : null}
      {dialog === "edit" ? (
        <EditSessionDialog
          slug={slug}
          session={session}
          topics={topics}
          onClose={() => {
            setDialog(null);
          }}
          onCancelSession={() => {
            setDialog("cancel");
          }}
        />
      ) : null}
      {dialog === "cancel" ? (
        <CancelSessionDialog
          slug={slug}
          session={session}
          onKeep={() => {
            setDialog("edit");
          }}
          onCancelled={() => {
            setDialog(null);
          }}
        />
      ) : null}
    </li>
  );
}
