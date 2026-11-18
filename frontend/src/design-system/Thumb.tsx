/**
 * A course or topic cover (spec feature 2; `Main.dc.html`: "topic illustrations take the place
 * of course covers"): the https cover when it loads, else the drawing for `kind`. The drawing is
 * a picture, so it never mirrors in RTL and its glyphs stay left to right.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { httpsUrlOrNull } from "./media";
import styles from "./Thumb.module.css";
import illus from "./TopicIllustration.module.css";
import { TOPIC_DRAWINGS, TOPIC_KINDS, type TopicKind } from "./topicIllustrations";

interface ThumbProps {
  /** The topic drawn when there is no cover; an unknown kind draws `js`, as the board does. */
  kind: string;
  /** Height in px; the width fills the container. */
  height: number;
  coverUrl?: string | null;
  /** The cover photo's alt text. */
  label?: string;
  /** True when the card already names the topic: hidden from screen readers. */
  decorative?: boolean;
}

function topicOf(kind: string): TopicKind {
  return TOPIC_KINDS.find((known) => known === kind) ?? "js";
}

/** Draws the cover photo, or the topic drawing with its label. */
export function Thumb({ kind, height, coverUrl, label, decorative = false }: ThumbProps) {
  const { t } = useTranslation();
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const cover = httpsUrlOrNull(coverUrl);
  const topic = topicOf(kind);

  if (cover && cover !== failedUrl) {
    return (
      <img
        className={styles.thumb}
        style={{ blockSize: height }}
        src={cover}
        alt={decorative ? "" : (label ?? t(`design-system:thumb.${topic}`))}
        loading="lazy"
        decoding="async"
        onError={() => {
          setFailedUrl(cover);
        }}
      />
    );
  }
  const a11y = decorative ? { "aria-hidden": true } : { role: "img", "aria-label": t(`design-system:thumb.${topic}`) };
  return (
    <svg
      className={styles.thumb}
      style={{ blockSize: height }}
      viewBox="0 0 320 180"
      preserveAspectRatio="xMidYMid slice"
      direction="ltr"
      {...a11y}
    >
      <rect width="320" height="180" style={{ fill: `var(--illus-cover-${topic})` }} />
      <circle cx="270" cy="30" r="70" className={illus.white} opacity="0.08" />
      <circle cx="30" cy="170" r="60" className={illus.shadow} opacity="0.07" />
      <g className={illus.white} opacity="0.18">
        <circle cx="40" cy="30" r="2" />
        <circle cx="60" cy="30" r="2" />
        <circle cx="40" cy="50" r="2" />
        <circle cx="60" cy="50" r="2" />
        <circle cx="280" cy="150" r="2" />
        <circle cx="260" cy="150" r="2" />
        <circle cx="280" cy="130" r="2" />
      </g>
      {TOPIC_DRAWINGS[topic]}
    </svg>
  );
}
