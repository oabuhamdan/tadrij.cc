/**
 * A person's picture (spec feature 2; `Main.dc.html`: "illustrated portraits are placeholders
 * for real photos"): their https photo when it loads, else their illustrated portrait, else
 * their initial on the student panel colours. The photo always wins when it exists.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import styles from "./Avatar.module.css";
import { initialOf } from "./initial";
import { httpsUrlOrNull } from "./media";
import { Portrait } from "./Portrait";
import type { PortraitKey } from "./portraits";

export interface AvatarPerson {
  name: string;
  photoUrl?: string | null;
  portrait?: PortraitKey;
}

interface AvatarProps extends AvatarPerson {
  /** Diameter in px (the board uses 28 to 160). */
  size: number;
  /** True when the name is already shown next to the avatar: hidden from screen readers. */
  decorative?: boolean;
}

/** Draws the photo, the portrait or the initial, in that order of preference. */
export function Avatar({ name, size, photoUrl, portrait, decorative = false }: AvatarProps) {
  const { t } = useTranslation();
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const photo = httpsUrlOrNull(photoUrl);
  const box = { inlineSize: size, blockSize: size };

  if (photo && photo !== failedUrl) {
    return (
      <img
        className={styles.avatar}
        style={box}
        src={photo}
        alt={decorative ? "" : name}
        width={size}
        height={size}
        loading="lazy"
        decoding="async"
        onError={() => {
          setFailedUrl(photo);
        }}
      />
    );
  }
  if (portrait) {
    return (
      <span className={styles.avatar} style={box}>
        <Portrait portrait={portrait} label={decorative ? undefined : t("design-system:avatar.illustrated", { name })} />
      </span>
    );
  }
  const a11y = decorative ? { "aria-hidden": true } : { role: "img", "aria-label": name };
  return (
    <span className={`${styles.avatar} ${styles.initial}`} style={{ ...box, fontSize: Math.round(size * 0.42) }} {...a11y}>
      {initialOf(name)}
    </span>
  );
}
