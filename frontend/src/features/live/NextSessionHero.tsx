/** The dark "Next session" card of P06: title, when and who, links, and the countdown boxes. */
import { useTranslation } from "react-i18next";
import { ButtonLink } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { AddToCalendarButton } from "./AddToCalendarButton";
import { Countdown } from "./Countdown";
import styles from "./NextSessionHero.module.css";
import type { LiveSessionCardData } from "./useLiveSessions";
import { useSessionWords } from "./useSessionWords";
import { useZoneLabel } from "./zoneLabel";

export function NextSessionHero({ session }: { session: LiveSessionCardData }) {
  const { t } = useTranslation();
  const words = useSessionWords();
  const zone = useZoneLabel();
  const title = useLocalized(session.title);
  const trainer = useLocalized(session.trainer.name);
  const path = useLocalized(session.path.title);

  return (
    <section className={styles.hero} aria-labelledby="live-next-title">
      <div className={styles.body}>
        <span className={styles.badge}>
          <span className={styles.pulse} aria-hidden="true" />
          {t("live:next")}
        </span>
        <h2 id="live-next-title" dir="auto" className={styles.title}>
          {title}
        </h2>
        <p className={styles.meta}>
          {t("live:hero.meta", {
            when: words.dateTime(session.starts_at),
            zone,
            platform: words.platform(session.platform),
            duration: words.duration(session.duration_minutes),
            trainer,
            path,
          })}
        </p>
        <div className={styles.actions}>
          <ButtonLink to={`/live/${session.slug}`} variant="accent" size="lg">
            {t("live:details")}
          </ButtonLink>
          <AddToCalendarButton slug={session.slug} tone="onInk" />
        </div>
      </div>
      <div className={styles.countdown}>
        <Countdown
          startsAt={session.starts_at}
          endsAt={session.ends_at}
          hasRecording={session.has_recording}
          variant="hero"
        />
      </div>
    </section>
  );
}
