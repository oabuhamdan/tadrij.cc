/**
 * The map of the owner's topics on desktop: each node a button at its stored place, lines that
 * follow "comes after", and a key. Uses the visitor map's pure layout and edges; the drawing is
 * always left to right and mirrored by reading direction like the visitor's.
 */
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { edgePath } from "../roadmap-map/edges";
import { physicalX, positionsOf } from "../roadmap-map/layout";
import styles from "./EditorMap.module.css";
import { nodeLabel } from "./nodeLabel";
import { NodeTile } from "./NodeTile";
import { Stripes } from "./Stripes";
import type { EditorNode } from "./topicRules";

const CARD_WIDTH = 128;
const CARD_HEIGHT = 56;

interface EditorMapProps {
  nodes: readonly EditorNode[];
  selected: string;
  onSelect: (slug: string) => void;
}

function MapLegend() {
  const { t } = useTranslation("path-editor");
  return (
    <ul className={styles.legend} aria-label={t("map.legend.label")}>
      <li className={styles.legendItem}>
        <span className={styles.keyOn} aria-hidden="true" />
        {t("map.legend.available")}
      </li>
      <li className={styles.legendItem}>
        <span className={styles.keyOff} aria-hidden="true" />
        {t("map.legend.unavailable")}
      </li>
    </ul>
  );
}

export function EditorMap({ nodes, selected, onSelect }: EditorMapProps) {
  const { t } = useTranslation("path-editor");
  const { lang, dir } = useLanguage();
  const layout = positionsOf(
    nodes.map((node) => ({
      slug: node.slug,
      comes_after: node.comes_after.map((parent) => parent.slug),
      map_x: node.map_x,
      map_y: node.map_y,
    })),
  );
  const centreOf = (slug: string) => {
    const point = layout.positions.get(slug);
    return point ? { x: physicalX(point.x, dir, layout.width), y: point.y } : null;
  };
  const edges = nodes.flatMap((node) =>
    node.comes_after.flatMap((parent) => {
      const from = centreOf(parent.slug);
      const to = centreOf(node.slug);
      const d = from && to ? edgePath(from, to) : "";
      return d ? [{ key: `${parent.slug}>${node.slug}`, d }] : [];
    }),
  );
  return (
    <div className={styles.scroller}>
      <div
        className={styles.canvas}
        dir="ltr"
        style={{ inlineSize: layout.width, blockSize: layout.height }}
      >
        <svg className={styles.edges} width={layout.width} height={layout.height} aria-hidden="true">
          {edges.map((edge) => (
            <path key={edge.key} d={edge.d} className={styles.edge} />
          ))}
        </svg>
        {nodes.map((node) => {
          const centre = centreOf(node.slug);
          if (!centre) return null;
          const title = node.title[lang];
          const isSelected = node.slug === selected;
          return (
            <div
              key={node.slug}
              className={styles.place}
              style={{
                insetInlineStart: centre.x - CARD_WIDTH / 2,
                insetBlockStart: centre.y - CARD_HEIGHT / 2,
              }}
            >
              <button
                type="button"
                className={`${styles.node} ${isSelected ? styles.selected : ""}`}
                dir={dir}
                aria-pressed={isSelected}
                data-node={node.slug}
                onClick={() => {
                  onSelect(node.slug);
                }}
              >
                <span className="visually-hidden">{nodeLabel(t, node, title)}</span>
                <NodeTile node={node} selected={isSelected} />
                <span className={styles.text} aria-hidden="true">
                  <span className={styles.title}>{title}</span>
                  {node.kind === "topic" ? <Stripes written={node.levels_available} /> : null}
                </span>
              </button>
            </div>
          );
        })}
      </div>
      <MapLegend />
    </div>
  );
}
