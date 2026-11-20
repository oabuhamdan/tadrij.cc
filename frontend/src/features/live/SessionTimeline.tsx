/** The dated timeline of sessions (the upcoming ones, or the recordings). */
import { SessionRow } from "./SessionRow";
import styles from "./SessionTimeline.module.css";
import type { LiveSessionCardData, LivePathData } from "./useLiveSessions";

interface SessionTimelineProps {
  sessions: LiveSessionCardData[];
  paths: LivePathData[];
  /** True on the Recordings tab: rows offer "Watch recording" instead of "Add to calendar". */
  recordings: boolean;
}

export function SessionTimeline({
  sessions,
  paths,
  recordings,
}: SessionTimelineProps) {
  return (
    <ol className={styles.list}>
      {sessions.map((session, index) => (
        <SessionRow
          key={session.slug}
          session={session}
          first={index === 0}
          pathRank={Math.max(
            0,
            paths.findIndex((path) => path.slug === session.path.slug),
          )}
          recording={recordings}
        />
      ))}
    </ol>
  );
}
