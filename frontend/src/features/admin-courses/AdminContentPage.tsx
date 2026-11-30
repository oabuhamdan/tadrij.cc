/** Courses and live sessions (A04) in the admin panel: the courses waiting for approval and the live schedule, in two tabs kept in `?tab=`. */
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { PanelLayout, useViewer, usePageTitle } from "../../app/shell";
import styles from "./AdminContentPage.module.css";
import { CONTENT_TABS, ContentTabs, PANEL_ID, tabId, type ContentTab } from "./ContentTabs";
import { CoursesPanel, LivePanel } from "./ListPanels";
import { useAdminCourses } from "./useAdminCourses";
import { useAdminLive } from "./useAdminLive";

/** The `?tab=` value, or "courses" when missing or unknown. */
function tabParam(value: string | null): ContentTab {
  return CONTENT_TABS.find((tab) => tab === value) ?? "courses";
}

/** The page: admin shell around the tabbed content. */
export function AdminContentPage() {
  const { t } = useTranslation("admin-courses");
  usePageTitle(t("page.title"));
  return (
    <PanelLayout panel="admin" active="content" back={{ to: "/admin", label: t("page.back") }} crumb={t("page.title")}>
      <Content />
    </PanelLayout>
  );
}

/** The panel guard stands in front for everyone else; this keeps the requests from running before the viewer is known. */
function Content() {
  const { t } = useTranslation("admin-courses");
  const { viewer } = useViewer();
  const isAdmin = viewer?.panels.includes("admin") === true;
  const [params, setParams] = useSearchParams();
  const tab = tabParam(params.get("tab"));
  const courses = useAdminCourses(isAdmin);
  const lives = useAdminLive(isAdmin && tab === "lives");

  return (
    <div className={styles.page}>
      <div>
        <h1 className={styles.title}>{t("page.title")}</h1>
        <p className={styles.lead}>{t("page.subtitle")}</p>
      </div>
      <ContentTabs
        selected={tab}
        waiting={courses.data?.pages[0]?.counts.in_review}
        onSelect={(next) => {
          setParams(next === "courses" ? {} : { tab: next }, { replace: true });
        }}
      />
      <div role="tabpanel" id={PANEL_ID} aria-labelledby={tabId(tab)} className={styles.panel}>
        {tab === "courses" ? <CoursesPanel query={courses} /> : <LivePanel query={lives} />}
      </div>
    </div>
  );
}
