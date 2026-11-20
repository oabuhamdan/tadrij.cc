/** The fork's content: one card per branch (the nodes after the fork); picking one selects that topic. Visitors are told signing up is what chooses a branch. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import type { MapNodeData, NeighbourData } from "./mapTypes";
import styles from "./ForkPanel.module.css";

interface ForkPanelProps {
  branches: readonly NeighbourData[];
  /** The map's nodes, for each branch's one-line description. */
  nodes: readonly MapNodeData[];
  isVisitor: boolean;
  onSelect: (slug: string) => void;
}

export function ForkPanel({
  branches,
  nodes,
  isVisitor,
  onSelect,
}: ForkPanelProps) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <div className={styles.fork}>
      <h3 className={styles.heading}>{t("roadmap-map:panel.fork.title")}</h3>
      <ul className={styles.branches}>
        {branches.map((branch) => {
          const description = nodes.find(
            (node) => node.slug === branch.slug,
          )?.description;
          return (
            <li key={branch.slug}>
              <button
                type="button"
                className={styles.branch}
                onClick={() => {
                  onSelect(branch.slug);
                }}
              >
                <strong>{branch.title[lang]}</strong>
                {description ? <span>{description[lang]}</span> : null}
              </button>
            </li>
          );
        })}
      </ul>
      {isVisitor ? (
        <p className={styles.note}>{t("roadmap-map:panel.fork.note")}</p>
      ) : null}
    </div>
  );
}
