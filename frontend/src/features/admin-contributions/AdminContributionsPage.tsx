/** Contributions and reports (A05) in the admin panel: for now the reports section; path cards and the table follow in later features. */
import { useTranslation } from "react-i18next";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import styles from "./AdminContributionsPage.module.css";
import { ReportsSection } from "./ReportsSection";

export function AdminContributionsPage() {
  const { t } = useTranslation("admin-contributions");
  usePageTitle(t("page.title"));
  return (
    <PanelLayout
      panel="admin"
      active="contrib"
      back={{ to: "/admin", label: t("page.back") }}
      crumb={t("page.title")}
    >
      <div className={styles.page}>
        <div>
          <h1 className={styles.title}>{t("page.title")}</h1>
          <p className={styles.lead}>{t("page.subtitle")}</p>
        </div>
        <AdminOnly />
      </div>
    </PanelLayout>
  );
}

/** The panel guard stands in front for everyone else; this only keeps the request from running before the viewer is known. */
function AdminOnly() {
  const { viewer } = useViewer();
  return <ReportsSection enabled={viewer?.panels.includes("admin") === true} />;
}
