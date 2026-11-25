/** Upcoming sessions of the trainer on their profile (P10 aside). Hidden when empty or error. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useLocalized } from "../../i18n/localized";
import styles from "./TrainerLivesAside.module.css";
import { useSessionWords } from "./useSessionWords";
import { useTrainerLives } from "./useTrainerLives";
import type { LiveSessionCardData } from "./useLiveSessions";

interface TrainerLivesAsideProps {
  trainer_slug: string;
}

export function TrainerLivesAside({ trainer_slug }: TrainerLivesAsideProps) {
  const { t } = useTranslation();
  const query = useTrainerLives(trainer_slug);
  const words = useSessionWords();

  // Loading or error: show nothing (aria-busy or silently hidden)
  if (query.isPending || query.isError) return null;

  // Empty: no upcoming sessions
  if (!query.data?.items || query.data.items.length === 0) return null;

  return (
    <aside className={styles.aside} aria-labelledby="trainer-lives-heading">
      <h2 id="trainer-lives-heading" className={styles.heading}>
        {t("live:trainerAside.title")}
      </h2>
      <ul className={styles.list}>
        {query.data.items.map((session) => (
          <SessionItem key={session.slug} session={session} words={words} />
        ))}
      </ul>
    </aside>
  );
}

interface SessionItemProps {
  session: LiveSessionCardData;
  words: ReturnType<typeof useSessionWords>;
}

function SessionItem({ session, words }: SessionItemProps) {
  const title = useLocalized(session.title);

  return (
    <li className={styles.item}>
      <Link to={`/live/${session.slug}`} className={styles.link}>
        <strong className={styles.title}>{title}</strong>
        <span className={styles.meta}>
          {words.row(session.starts_at)} · {words.platform(session.platform)}
        </span>
      </Link>
    </li>
  );
}
