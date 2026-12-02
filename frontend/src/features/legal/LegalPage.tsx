/** A legal document page: draft notice while unreviewed, title, intro and the document's sections. */
import { useTranslation } from "react-i18next";
import { Card } from "../../design-system";
import { HOME_PATH, SiteLayout, usePageTitle, useSiteInfo } from "../../app/shell";
import { DraftNotice } from "./DraftNotice";
import styles from "./Legal.module.css";
import { LegalSection } from "./LegalSection";
import { LEGAL_SECTIONS, type LegalDocumentName } from "./sections";
import { useIsDraft } from "./useIsDraft";

/** The address shown while `GET /api/site` has not answered (the text still reads in full). */
const EMAIL_FALLBACK = "…";

export function LegalPage({ doc }: { doc: LegalDocumentName }) {
  const { t } = useTranslation("legal");
  const site = useSiteInfo();
  const isDraft = useIsDraft();
  const title = t(`${doc}.title`);
  const description = t(`${doc}.description`);
  usePageTitle(title, { description: isDraft ? `${t("draft.descriptionPrefix")}${description}` : description });

  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("back") }} crumb={title}>
      <div className={styles.page}>
        {isDraft ? <DraftNotice /> : null}
        <div className={styles.head}>
          <h1 className={styles.title}>{title}</h1>
          <p className={styles.intro}>{t(`${doc}.intro`)}</p>
        </div>
        <Card className={styles.document}>
          {LEGAL_SECTIONS[doc].map((section) => (
            <LegalSection key={section} doc={doc} section={section} email={site?.contact_email ?? EMAIL_FALLBACK} />
          ))}
        </Card>
      </div>
    </SiteLayout>
  );
}
