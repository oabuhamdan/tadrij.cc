/** `/design-system`: every shared component on one page (dev and e2e builds only). */
import { useTranslation } from "react-i18next";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import { AlertsSection, ButtonsSection, CardsSection, FieldSection, TagsSection } from "./ControlSections";
import styles from "./DesignPreview.module.css";
import { CoversSection, DepthSection, PhotosSection, PortraitsSection, StatsSection } from "./DisplaySections";
import { ModalSection, StatesSection, ToastsSection } from "./FeedbackSections";
import { PaletteSection, TypeSection } from "./FoundationSections";

/** The preview page, inside the site layout with a back bar to Home. */
export function DesignPreviewPage() {
  const { t } = useTranslation();
  usePageTitle(t("design-preview:title"));
  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("design-preview:title")}>
      <div className={styles.page}>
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
      </div>
    </SiteLayout>
  );
}
