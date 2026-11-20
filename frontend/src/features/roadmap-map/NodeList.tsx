/** The same nodes as an ordered list in route order: name, "state · depth", opens the topic. Also the screen-reader view of the map. */
import { useTranslation } from "react-i18next";
import { ChevronForward } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import { depthText } from "./depthText";
import type { MapNodeData } from "./mapTypes";
import styles from "./NodeList.module.css";
import { visitorState } from "./nodeState";

interface NodeListProps {
  nodes: readonly MapNodeData[];
  selected: string | null;
  onSelect: (slug: string) => void;
}

function NodeRow({
  node,
  selected,
  onSelect,
}: {
  node: MapNodeData;
  selected: boolean;
  onSelect: (slug: string) => void;
}) {
  const { t } = useTranslation();
  const title = useLocalized(node.title);
  const state = visitorState(node);
  const depth = depthText(node);
  return (
    <li className={styles.row}>
      <button
        type="button"
        className={styles.button}
        data-node={node.slug}
        aria-current={selected || undefined}
        onClick={() => {
          onSelect(node.slug);
        }}
      >
        <span
          className={`${styles.dot} ${styles[state] ?? ""}`}
          aria-hidden="true"
        />
        <span className={styles.text}>
          <strong className={styles.title}>{title}</strong>
          <span className={styles.meta}>
            {t("roadmap-map:listRow", {
              state: t(`roadmap-map:state.${state}`),
              depth: t(`roadmap-map:depthText.${depth.key}`, {
                count: depth.count,
              }),
            })}
          </span>
        </span>
        <ChevronForward />
      </button>
    </li>
  );
}

export function NodeList({ nodes, selected, onSelect }: NodeListProps) {
  const { t } = useTranslation();
  return (
    <ol className={styles.list} aria-label={t("roadmap-map:listLabel")}>
      {nodes.map((node) => (
        <NodeRow
          key={node.slug}
          node={node}
          selected={selected === node.slug}
          onSelect={onSelect}
        />
      ))}
    </ol>
  );
}
