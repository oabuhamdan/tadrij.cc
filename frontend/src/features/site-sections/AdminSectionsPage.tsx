/** "Site sections" in the admin panel: one switch per public section; Roadmaps is locked on (roadmap item 25, ADR 0015). */
import { useTranslation } from "react-i18next";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import { ErrorState, LoadingState } from "../../design-system";
import styles from "./AdminSectionsPage.module.css";
import { SectionRow } from "./SectionRow";
import { useAdminSections } from "./useAdminSections";

/** The page: admin shell around the list. */
export function AdminSectionsPage() {
  const { t } = useTranslation("site-sections");
  usePageTitle(t("page.title"));
  return (
    <PanelLayout panel="admin" active="sections" back={{ to: "/admin", label: t("page.back") }} crumb={t("page.title")}>
      <Content />
    </PanelLayout>
  );
}

/** Waits for the viewer to be an admin before asking; the panel guard stands in front for everyone else. */
function Content() {
  const { t } = useTranslation("site-sections");
  const { viewer } = useViewer();
  const query = useAdminSections(viewer?.panels.includes("admin") === true);
  const live = query.data?.find((section) => section.key === "live");
  return (
    <div className={styles.page}>
      <div>
        <h1 className={styles.title}>{t("page.title")}</h1>
        <p className={styles.lead}>{t("page.help")}</p>
      </div>
      {query.isError ? (
        <ErrorState title={t("error.title")} body={t("error.body")} onRetry={() => void query.refetch()} />
      ) : !query.data ? (
        <LoadingState />
      ) : (
        <ul className={styles.list}>
          {query.data.map((section) => (
            <SectionRow key={section.key} section={section} liveHidden={live?.effective === false} />
          ))}
        </ul>
      )}
    </div>
  );
}
