/** The body of the selected tab: the topic map and the links editor. */
import { useTranslation } from "react-i18next";
import { LinksTab } from "./LinksTab";
import { panelId, tabId, type EditorTab } from "./EditorTabs";
import styles from "./TabPanels.module.css";
import { TopicMapTab } from "./TopicMapTab";
import type { EditorOverview } from "./usePathEditor";

export function TabPanel({
  tab,
  slug,
  overview,
}: {
  tab: EditorTab;
  slug: string;
  overview: EditorOverview;
}) {
  const { t } = useTranslation("path-editor");
  return (
    <section
      role="tabpanel"
      id={panelId(tab)}
      aria-labelledby={tabId(tab)}
      className={`${styles.panel} ${tab === "content" ? styles.flush : ""}`}
    >
      {tab === "content" ? (
        <TopicMapTab slug={slug} nodes={overview.topics} />
      ) : (
        <>
          <h2 className={styles.heading}>{t("tabs.linksTitle")}</h2>
          <LinksTab slug={slug} title={overview.title} initial={overview.links} />
        </>
      )}
    </section>
  );
}
