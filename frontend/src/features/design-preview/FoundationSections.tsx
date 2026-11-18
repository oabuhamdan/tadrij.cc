/** Preview of the foundations: colour tokens and the type scale. */
import { useTranslation } from "react-i18next";
import styles from "./DesignPreview.module.css";
import { PreviewSection } from "./PreviewSection";

/** The colour tokens shown as swatches (names from `src/design-system/tokens.css`). */
const SWATCHES = [
  "--color-ink",
  "--color-brand",
  "--color-brand-deep",
  "--color-mist",
  "--color-mist-strong",
  "--color-amber",
  "--color-amber-strong",
  "--color-amber-deep",
  "--color-amber-text",
  "--color-amber-soft",
  "--color-text",
  "--color-text-muted",
  "--color-text-soft",
  "--color-surface",
  "--color-surface-subtle",
  "--color-ground",
  "--color-neutral-100",
  "--color-neutral-200",
  "--color-neutral-300",
  "--color-neutral-500",
  "--color-disabled-text",
  "--color-error",
  "--color-error-text",
  "--color-error-soft",
  "--color-depth-off",
  "--color-trail",
  "--color-ring-track",
  "--color-ring-track-off",
  "--color-panel-student-bg",
  "--color-panel-owner-bg",
  "--color-panel-admin-bg",
] as const;

/** Every colour token as a swatch with its name. */
export function PaletteSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-palette" title={t("design-preview:palette.title")}>
      <ul className={styles.swatches}>
        {SWATCHES.map((token) => (
          <li key={token} className={styles.swatch}>
            {/* The swatch colour is set through the CSSOM (allowed by the CSP), from the token. */}
            <span className={styles.chip} style={{ background: `var(${token})` }} />
            <code dir="ltr" className={styles.token}>
              {token}
            </code>
          </li>
        ))}
      </ul>
    </PreviewSection>
  );
}

/** The type scale: display, h2, h3, body and small, in the current language. */
export function TypeSection() {
  const { t } = useTranslation();
  return (
    <PreviewSection id="preview-type" title={t("design-preview:type.title")}>
      <p className={styles.display}>{t("design-preview:type.display")}</p>
      <p className={styles.h2}>{t("design-preview:type.h2")}</p>
      <p className={styles.h3}>{t("design-preview:type.h3")}</p>
      <p className={styles.bodyText}>{t("design-preview:type.body")}</p>
      <p className={styles.small}>{t("design-preview:type.small")}</p>
    </PreviewSection>
  );
}
