/** The same nodes as buttons in route order, for screens under 860 px (design O03) and as the plain view of the map. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./EditorNodeList.module.css";
import { nodeLabel } from "./nodeLabel";
import { NodeTile } from "./NodeTile";
import { Stripes } from "./Stripes";
import type { EditorNode } from "./topicRules";

interface EditorNodeListProps {
  nodes: readonly EditorNode[];
  selected: string;
  onSelect: (slug: string) => void;
}

export function EditorNodeList({ nodes, selected, onSelect }: EditorNodeListProps) {
  const { t } = useTranslation("path-editor");
  const { lang } = useLanguage();
  return (
    <ol className={styles.list} aria-label={t("map.listLabel")}>
      {nodes.map((node) => {
        const title = node.title[lang];
        const isSelected = node.slug === selected;
        return (
          <li key={node.slug}>
            <button
              type="button"
              className={`${styles.row} ${isSelected ? styles.selected : ""}`}
              aria-pressed={isSelected}
              data-node={node.slug}
              onClick={() => {
                onSelect(node.slug);
              }}
            >
              <span className="visually-hidden">{nodeLabel(t, node, title)}</span>
              <NodeTile node={node} selected={isSelected} />
              <span className={styles.title} aria-hidden="true">
                {title}
              </span>
              {node.kind === "topic" ? (
                <Stripes written={node.levels_available} />
              ) : (
                <span className={styles.kind} aria-hidden="true">
                  {t(`tabs.kind.${node.kind}`)}
                </span>
              )}
            </button>
          </li>
        );
      })}
    </ol>
  );
}
