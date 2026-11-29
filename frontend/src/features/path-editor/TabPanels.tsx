/** The body of the selected tab: the topics as a list until the topic map (feature 3) replaces it, and the links editor. */
import { useTranslation } from "react-i18next";
import { useLocalized, type Localized } from "../../i18n/localized";
import { LinksTab } from "./LinksTab";
import { panelId, tabId, type EditorTab } from "./EditorTabs";
import styles from "./TabPanels.module.css";
import type { EditorOverview } from "./usePathEditor";

function Text({ value }: { value: Localized }) {
  return <>{useLocalized(value)}</>;
}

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
  const empty = tab === "content" && overview.topics.length === 0;
  return (
    <section
      role="tabpanel"
      id={panelId(tab)}
      aria-labelledby={tabId(tab)}
      className={styles.panel}
    >
      <h2 className={styles.heading}>{t(`tabs.${tab}Title`)}</h2>
      {empty ? <p className={styles.empty}>{t(`tabs.${tab}Empty`)}</p> : null}
      {tab === "content" ? (
        <ol className={styles.list}>
          {overview.topics.map((node) => (
            <li key={node.slug} className={styles.item}>
              <span dir="auto">
                <Text value={node.title} />
              </span>
              {node.kind === "topic" ? (
                <span className={styles.meta}>
                  {t("tabs.levelsOf", { count: node.levels_available })}
                </span>
              ) : (
                <span className={styles.meta}>
                  {t(`tabs.kind.${node.kind}`)}
                </span>
              )}
            </li>
          ))}
        </ol>
      ) : (
        <LinksTab slug={slug} title={overview.title} initial={overview.links} />
      )}
    </section>
  );
}
