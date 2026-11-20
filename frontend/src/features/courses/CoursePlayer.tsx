/** The lesson player: a poster with a play button; only the press loads the sandboxed video frame (no third-party request before it). */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Thumb } from "../../design-system";
import { httpsUrlOrNull } from "../../design-system/media";
import styles from "./CoursePlayer.module.css";
import type { CourseDetailData } from "./useCourse";

interface CoursePlayerProps {
  coverKind: CourseDetailData["cover_kind"];
  lessonTitle: string;
  videoUrl: string | null;
  length: string;
}

/** Remount with `key` per lesson so a new lesson starts at the poster. */
export function CoursePlayer({
  coverKind,
  lessonTitle,
  videoUrl,
  length,
}: CoursePlayerProps) {
  const { t } = useTranslation();
  const [loaded, setLoaded] = useState(false);
  const url = httpsUrlOrNull(videoUrl);

  if (url && loaded) {
    return (
      <div className={styles.box}>
        <iframe
          className={styles.frame}
          src={url}
          title={lessonTitle}
          loading="lazy"
          sandbox="allow-scripts allow-same-origin allow-presentation"
          allow="fullscreen"
          allowFullScreen
          referrerPolicy="strict-origin-when-cross-origin"
        />
      </div>
    );
  }

  return (
    <div className={styles.box}>
      <div className={styles.poster} aria-hidden="true">
        <Thumb kind={coverKind} height={400} decorative />
      </div>
      {url ? (
        <button
          type="button"
          className={styles.play}
          aria-label={t("courses:course.player.play", { title: lessonTitle })}
          onClick={() => {
            setLoaded(true);
          }}
        >
          <svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M8 5v14l11-7z" className={styles.playIcon} />
          </svg>
        </button>
      ) : (
        <p className={styles.unavailable}>
          {t("courses:course.player.unavailable")}
        </p>
      )}
      <span className={styles.length} dir="ltr">
        {length}
      </span>
    </div>
  );
}
