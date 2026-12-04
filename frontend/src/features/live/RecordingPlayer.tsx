/**
 * The recording of an ended session. An embeddable one (YouTube or Vimeo on the privacy domain) loads
 * only on a click, in a lazy sandboxed iframe; any other link opens in a new tab (README.md "Media").
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { httpsUrlOrNull } from "../../design-system/media";
import styles from "./RecordingPlayer.module.css";
import type { LiveSessionDetailData } from "./useLiveSession";

interface RecordingPlayerProps {
  session: LiveSessionDetailData;
  title: string;
}

export function RecordingPlayer({ session, title }: RecordingPlayerProps) {
  const { t } = useTranslation();
  const [playing, setPlaying] = useState(false);
  const link = httpsUrlOrNull(session.recording_url);
  const embed = httpsUrlOrNull(session.recording_embed_url);
  if (!link) return null;

  return (
    <section className={styles.panel} aria-labelledby="live-recording">
      <h2 id="live-recording" className={styles.heading}>
        {t("live:session.recording.title")}
      </h2>
      {embed && playing ? (
        <iframe
          className={styles.frame}
          src={embed}
          title={t("live:session.recording.frameTitle", { title })}
          loading="lazy"
          sandbox="allow-scripts allow-same-origin allow-presentation"
          allow="fullscreen; picture-in-picture"
          referrerPolicy="strict-origin-when-cross-origin"
          allowFullScreen
        />
      ) : embed ? (
        <button
          type="button"
          className={styles.poster}
          onClick={() => {
            setPlaying(true);
          }}
        >
          <span className={styles.play} aria-hidden="true" />
          {t("live:session.recording.play")}
        </button>
      ) : (
        <a
          className={styles.open}
          href={link}
          target="_blank"
          rel="noopener noreferrer"
        >
          {t("live:session.recording.open")}
          <span className="visually-hidden">
            {" "}
            {t("live:session.newTab")}
          </span>
        </a>
      )}
    </section>
  );
}
