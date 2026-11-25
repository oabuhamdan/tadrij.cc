/** The loaded session page: header, what to prepare and the linked topic on one side, the facts and join panel and trainer on the other. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import { JoinPanel } from "./JoinPanel";
import { LinkedPathChip } from "./LinkedPathChip";
import styles from "./SessionDetail.module.css";
import { SessionFacts } from "./SessionFacts";
import { SessionHeader } from "./SessionHeader";
import { SessionTrainerCard } from "./SessionTrainerCard";
import { PrepareList } from "./PrepareList";
import { RecordingPlayer } from "./RecordingPlayer";
import { useRefetchAtBoundaries } from "./useLiveSession";
import type { LiveSessionDetailData } from "./useLiveSession";

interface SessionDetailProps {
  session: LiveSessionDetailData;
  refetch: () => unknown;
}

export function SessionDetail({ session, refetch }: SessionDetailProps) {
  const { t } = useTranslation();
  const title = useLocalized(session.title);
  useRefetchAtBoundaries(session, refetch);

  return (
    <div className={styles.page}>
      <div className={styles.main}>
        <SessionHeader session={session} />
        <RecordingPlayer session={session} title={title} />
        {session.prepare.length > 0 ? (
          <PrepareList items={session.prepare} />
        ) : null}
        <section
          className={styles.card}
          aria-label={t("live:session.linkedTo")}
        >
          <span className={styles.muted}>{t("live:session.linkedTo")}</span>
          <LinkedPathChip linked={session.linked} />
        </section>
      </div>
      <aside className={styles.aside}>
        <section className={styles.card}>
          <SessionFacts session={session} />
          <JoinPanel session={session} />
        </section>
        <SessionTrainerCard trainer={session.trainer} />
      </aside>
    </div>
  );
}
