/** P11 Contact Us: intro, the form card (or its confirmation) and the side column. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Card } from "../../design-system";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import styles from "./Contact.module.css";
import { ContactFaq } from "./ContactFaq";
import { ContactForm } from "./ContactForm";
import { ContactSent } from "./ContactSent";
import { OtherWays } from "./OtherWays";

export function ContactPage() {
  const { t } = useTranslation();
  const title = t("contact:title");
  usePageTitle(title);
  const [sent, setSent] = useState(false);
  const [round, setRound] = useState(0);

  return (
    <SiteLayout active="contact" back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={title}>
      <div className={styles.page}>
        <div className={styles.head}>
          <h1 className={styles.title}>{title}</h1>
          <p className={styles.intro}>{t("contact:intro")}</p>
        </div>
        <div className={styles.columns}>
          <Card className={styles.formCard}>
            {sent ? (
              <ContactSent
                onAgain={() => {
                  setSent(false);
                  setRound((current) => current + 1);
                }}
              />
            ) : (
              <ContactForm key={round} focusNameOnMount={round > 0} onSent={() => setSent(true)} />
            )}
          </Card>
          <aside className={styles.aside}>
            <OtherWays />
            <ContactFaq />
          </aside>
        </div>
      </div>
    </SiteLayout>
  );
}
