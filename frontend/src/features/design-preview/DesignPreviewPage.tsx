/** `/design-system`: every shared component on one page (dev and e2e builds only). */
import { useTranslation } from "react-i18next";
import { SkipLink } from "../../design-system";
import { AlertsSection, ButtonsSection, CardsSection, FieldSection, TagsSection } from "./ControlSections";
import styles from "./DesignPreview.module.css";
import { CoversSection, DepthSection, PhotosSection, PortraitsSection, StatsSection } from "./DisplaySections";
import { ModalSection, StatesSection, ToastsSection } from "./FeedbackSections";
import { PaletteSection, TypeSection } from "./FoundationSections";

/** The preview page; a bare `main` until the site layout exists (spec feature 3). */
export function DesignPreviewPage() {
  const { t } = useTranslation();
  return (
    <>
      <SkipLink />
      <main id="main" tabIndex={-1} className={styles.page}>
        <h1 className={styles.title}>{t("design-preview:title")}</h1>
        <p className={styles.intro}>{t("design-preview:intro")}</p>
        <PaletteSection />
        <TypeSection />
        <ButtonsSection />
        <TagsSection />
        <CardsSection />
        <FieldSection />
        <AlertsSection />
        <ToastsSection />
        <ModalSection />
        <StatesSection />
        <PortraitsSection />
        <PhotosSection />
        <CoversSection />
        <DepthSection />
        <StatsSection />
      </main>
    </>
  );
}
