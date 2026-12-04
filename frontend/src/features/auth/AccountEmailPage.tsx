/** The frame of the three account-email pages: the site layout with one narrow card, titled and private. */
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { HOME_PATH, SiteLayout, usePageTitle } from "../../app/shell";
import styles from "./AccountEmailPage.module.css";

interface AccountEmailPageProps {
  title: string;
  children: ReactNode;
}

/** A card with the page's `h1` and its content; the tab title is the same text. */
export function AccountEmailPage({ title, children }: AccountEmailPageProps) {
  const { t } = useTranslation();
  usePageTitle(title);
  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={title}>
      <div className={styles.page}>
        <section className={styles.card}>
          <h1 className={styles.heading}>{title}</h1>
          {children}
        </section>
      </div>
    </SiteLayout>
  );
}
