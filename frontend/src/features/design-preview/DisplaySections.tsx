/** Preview of the display components: portraits, photos, covers, the depth switch, stat tiles. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Avatar, AvatarStack, DepthSwitch, PORTRAIT_KEYS, StatTile, Thumb, type Depth } from "../../design-system";
import styles from "./DesignPreview.module.css";
import { PreviewSection } from "./PreviewSection";

/**
 * Sample media on the default media host (`MEDIA_BASE_URL` in `.env.example`); e2e answers
 * these locally. The broken one is made to fail by its journey.
 */
export const SAMPLE_MEDIA = {
  photo: "https://picsum.photos/id/64/160/160",
  brokenPhoto: "https://picsum.photos/id/0/broken.jpg",
  insecurePhoto: "http://picsum.photos/id/65/160/160",
  cover: "https://picsum.photos/id/180/640/360",
  brokenCover: "https://picsum.photos/id/0/broken-cover.jpg",
} as const;

/** All twelve portraits at the board's 84px. */
export function PortraitsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-portraits" title={t("design-preview:display.portraitsTitle")}>
      <ul className={styles.avatars}>
        {PORTRAIT_KEYS.map((key) => (
          <li key={key}>
            <Avatar name={t(`design-preview:display.people.${key}`)} portrait={key} size={84} />
          </li>
        ))}
      </ul>
    </PreviewSection>
  );
}

/** A photo, a failing photo, a non-https photo, an initial, and an avatar stack. */
export function PhotosSection() {
  const { t } = useTranslation();
  const person = (key: (typeof PORTRAIT_KEYS)[number]) => ({ name: t(`design-preview:display.people.${key}`), portrait: key });
  const samples = [
    { caption: t("design-preview:display.photo"), person: { ...person("p03"), photoUrl: SAMPLE_MEDIA.photo } },
    { caption: t("design-preview:display.brokenPhoto"), person: { ...person("p02"), photoUrl: SAMPLE_MEDIA.brokenPhoto } },
    { caption: t("design-preview:display.insecurePhoto"), person: { ...person("p06"), photoUrl: SAMPLE_MEDIA.insecurePhoto } },
    { caption: t("design-preview:display.initialOnly"), person: { name: t("design-preview:display.initialName") } },
  ];
  return (
    <PreviewSection id="preview-photos" title={t("design-preview:display.photosTitle")}>
      <div className={styles.grid}>
        {samples.map(({ caption, person: sample }) => (
          <figure key={caption} className={styles.figure}>
            <Avatar {...sample} size={96} />
            <figcaption className={styles.small}>{caption}</figcaption>
          </figure>
        ))}
      </div>
      <AvatarStack people={(["p01", "p02", "p03", "p05", "p04"] as const).map(person)} size={44} label={t("design-preview:display.stack")} />
    </PreviewSection>
  );
}

/** A cover image, a cover that fails to load and the neutral placeholder. */
export function CoversSection() {
  const { t } = useTranslation();
  const covers = [
    { key: "photo", coverUrl: SAMPLE_MEDIA.cover },
    { key: "broken", coverUrl: SAMPLE_MEDIA.brokenCover },
    { key: "placeholder", coverUrl: null },
  ] as const;
  return (
    <PreviewSection id="preview-covers" title={t("design-preview:display.coversTitle")}>
      <ul className={styles.covers}>
        {covers.map(({ key, coverUrl }) => (
          <li key={key}>
            <figure className={styles.figure}>
              <div className={styles.cover}>
                <Thumb height={150} coverUrl={coverUrl} label={key === "photo" ? t("design-preview:display.coverPhoto") : t("design-system:thumb.placeholder")} />
              </div>
              <figcaption className={styles.small}>{t(`design-preview:display.coverCaption.${key}`)}</figcaption>
            </figure>
          </li>
        ))}
      </ul>
    </PreviewSection>
  );
}

/** The depth switch, controlled here as a screen would; the chosen depth is shown beside it. */
export function DepthSection() {
  const { t } = useTranslation();
  const [depth, setDepth] = useState<Depth>("practitioner");
  return (
    <PreviewSection id="preview-depth" title={t("design-preview:display.depthTitle")}>
      <DepthSwitch value={depth} onChange={setDepth} />
      <p className={styles.small} data-testid="depth-chosen">
        {t("design-preview:display.depthChosen", { depth: t(`design-system:depth.${depth}`) })}
      </p>
    </PreviewSection>
  );
}

/** Three stat tiles, one with a trend line (the board's tile). */
export function StatsSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-stats" title={t("design-preview:display.statsTitle")}>
      <div className={styles.stats}>
        <StatTile
          caption={t("design-preview:display.statCaption")}
          value={4812}
          label={t("design-preview:display.statUsers")}
          trend={[3, 7, 6, 11, 14, 13, 18, 20, 23, 26]}
        />
        <StatTile value={12} label={t("design-preview:display.statPaths")} />
        <StatTile value={57} label={t("design-preview:display.statContributions")} />
      </div>
    </PreviewSection>
  );
}
