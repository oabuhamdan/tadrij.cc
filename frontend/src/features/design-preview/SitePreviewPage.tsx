/**
 * `/design-system/site/:section`: a sample public page in `SiteLayout` with that navbar section
 * current, so journeys can check the active item (dev and e2e builds only). Unknown sections
 * show the not-found page.
 */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { NotFoundPage } from "../../app/NotFoundPage";
import { HOME_PATH, PUBLIC_SECTIONS, SiteLayout, usePageTitle, type PublicSection } from "../../app/shell";
import styles from "./DesignPreview.module.css";

function asSection(value: string | undefined): PublicSection | null {
  return PUBLIC_SECTIONS.find((section) => section === value) ?? null;
}

export function SitePreviewPage() {
  const section = asSection(useParams().section);
  if (section === null) return <NotFoundPage />;
  return <SectionSample section={section} />;
}

function SectionSample({ section }: { section: PublicSection }) {
  const { t } = useTranslation();
  const title = t(`app:nav.${section}`);
  usePageTitle(title);
  return (
    <SiteLayout active={section} back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={title}>
      <div className={styles.page}>
        <h1 className={styles.title}>{title}</h1>
        <p className={styles.intro}>{t("design-preview:site.intro")}</p>
      </div>
    </SiteLayout>
  );
}
