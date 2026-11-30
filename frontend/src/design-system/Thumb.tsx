/**
 * A path or course cover (spec feature 2 "covers"): the https cover image when it loads, else
 * one neutral placeholder drawing (a trail with three nodes). The placeholder is a picture, so
 * it never mirrors in RTL. The box height is fixed, so a failed image does not shift the layout.
 */
import { useState } from "react";
import { httpsUrlOrNull } from "./media";
import styles from "./Thumb.module.css";

type ThumbProps = {
  /** Height in px; the width fills the container. */
  height: number;
  coverUrl?: string | null;
} & (
  | { /** True when the card already names the path: empty alt, hidden from screen readers. */ decorative: true; label?: undefined }
  | { decorative?: false; /** The cover image's alt text and the placeholder's label. */ label: string }
);

/** Draws the cover image, or the neutral placeholder when there is none or it fails to load. */
export function Thumb({ height, coverUrl, label, decorative = false }: ThumbProps) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const cover = httpsUrlOrNull(coverUrl);

  if (cover && cover !== failedUrl) {
    return (
      <img
        className={styles.thumb}
        style={{ blockSize: height }}
        src={cover}
        alt={decorative ? "" : label}
        loading="lazy"
        decoding="async"
        onError={() => {
          setFailedUrl(cover);
        }}
      />
    );
  }
  const a11y = decorative ? { "aria-hidden": true } : { role: "img", "aria-label": label };
  return (
    <svg
      className={styles.thumb}
      style={{ blockSize: height }}
      viewBox="0 0 320 180"
      preserveAspectRatio="xMidYMid slice"
      direction="ltr"
      {...a11y}
    >
      <rect width="320" height="180" style={{ fill: "var(--illus-cover-neutral)" }} />
      <circle cx="270" cy="30" r="70" className={styles.white} opacity="0.08" />
      <circle cx="30" cy="170" r="60" className={styles.shadow} opacity="0.07" />
      <path d="M70 130 C 110 130 120 60 160 60 S 210 120 250 60" className={styles.trail} />
      <circle cx="70" cy="130" r="9" className={styles.white} />
      <circle cx="160" cy="60" r="9" className={styles.white} />
      <circle cx="250" cy="60" r="9" className={styles.amber} />
    </svg>
  );
}
