/** The drawn map: "comes after" lines and the nodes at their stored (or computed) positions, mirrored by reading direction. */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { edgePath } from "./edges";
import { physicalX, positionsOf } from "./layout";
import type { MapNodeData } from "./mapTypes";
import styles from "./MapView.module.css";
import { MapNode } from "./MapNode";
import { startNodeSlug, visitorState } from "./nodeState";

interface MapViewProps {
  nodes: readonly MapNodeData[];
  selected: string | null;
  onSelect: (slug: string) => void;
}

export function MapView({ nodes, selected, onSelect }: MapViewProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const layout = positionsOf(nodes);
  const start = startNodeSlug(nodes);
  const mirrored = dir === "rtl";

  const edges = nodes.flatMap((node) =>
    node.comes_after.flatMap((afterSlug) => {
      const from = layout.positions.get(afterSlug);
      const to = layout.positions.get(node.slug);
      if (!from || !to) return [];
      const d = edgePath(
        { x: physicalX(from.x, dir), y: from.y },
        { x: physicalX(to.x, dir), y: to.y },
      );
      return d ? [{ key: `${afterSlug}>${node.slug}`, d }] : [];
    }),
  );

  return (
    <div
      className={styles.viewport}
      role="region"
      aria-label={t("roadmap-map:mapLabel")}
    >
      {selected === null ? (
        <div className={styles.hintRow}>
          <span className={styles.hint}>{t("roadmap-map:hint")}</span>
        </div>
      ) : null}
      <div
        className={styles.canvas}
        style={{ inlineSize: layout.width, blockSize: layout.height }}
      >
        <svg
          className={styles.edges}
          width={layout.width}
          height={layout.height}
          aria-hidden="true"
        >
          {edges.map((edge) => (
            <path key={edge.key} d={edge.d} className={styles.edge} />
          ))}
        </svg>
        {nodes.map((node) => {
          const point = layout.positions.get(node.slug);
          if (!point) return null;
          return (
            <MapNode
              key={node.slug}
              node={node}
              state={visitorState(node)}
              x={point.x}
              y={point.y}
              selected={selected === node.slug}
              isStart={start === node.slug}
              mirrored={mirrored}
              onSelect={onSelect}
            />
          );
        })}
      </div>
    </div>
  );
}
