/**
 * The map of the owner's topics on desktop: each node a button at its stored place, lines that
 * follow "comes after", and a key. Uses the visitor map's pure layout and edges; the drawing is
 * always left to right and mirrored by reading direction like the visitor's.
 */
import { useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { edgePath } from "../roadmap-map/edges";
import { physicalX, positionsOf, type Point } from "../roadmap-map/layout";
import { clampPoint, placedAt, type MapDepth } from "./depthPlacement";
import styles from "./EditorMap.module.css";
import { nodeLabel } from "./nodeLabel";
import { NodeTile } from "./NodeTile";
import { Stripes } from "./Stripes";
import type { EditorNode } from "./topicRules";

const CARD_WIDTH = 128;
const CARD_HEIGHT = 56;

const KEY_STEP = 10;
const DRAG_SLOP = 5;

interface EditorMapProps {
  nodes: readonly EditorNode[];
  selected: string;
  onSelect: (slug: string) => void;
  /** 0 is the base layout (nothing moves); 1..3 show that depth and let a topic be moved on it. */
  depth: MapDepth;
  /**
   * Gives topics their own place at the depth, in order: the moved topic, and, while the map is a
   * computed layout (a topic without stored coordinates), every other topic at its drawn place so
   * the depth becomes a complete layout of its own.
   */
  onMove: (moves: { slug: string; point: Point }[]) => void;
}

interface Nudge {
  slug: string;
  point: Point;
  nodes: readonly EditorNode[];
  depth: MapDepth;
}

interface Drag {
  slug: string;
  from: { x: number; y: number };
  point: Point;
  moved: boolean;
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

export function EditorMap({ nodes, selected, onSelect, depth, onMove }: EditorMapProps) {
  const { t } = useTranslation("path-editor");
  const { lang, dir } = useLanguage();
  const placed = placedAt(nodes, depth);
  const [drag, setDrag] = useState<Drag | null>(null);
  const [moved, setMoved] = useState<Nudge | null>(null);
  const dragRef = useRef<Drag | null>(null);
  const suppressClick = useRef(false);
  const layout = positionsOf(
    placed.map((item) => ({
      slug: item.node.slug,
      comes_after: item.comes_after,
      map_x: item.map_x,
      map_y: item.map_y,
    })),
  );
  // A moved topic stays where it was dropped until the server's answer replaces the nodes.
  const nudged = moved?.nodes === nodes && moved.depth === depth ? moved : null;
  const setNudged = (next: { slug: string; point: Point }) => {
    setMoved({ ...next, nodes, depth });
  };
  const logicalOf = (slug: string): Point | undefined => {
    if (drag?.slug === slug) return drag.point;
    if (nudged?.slug === slug) return nudged.point;
    return layout.positions.get(slug);
  };
  const centreOf = (slug: string) => {
    const point = logicalOf(slug);
    return point ? { x: physicalX(point.x, dir, layout.width), y: point.y } : null;
  };
  const edges = placed.flatMap((item) =>
    item.comes_after.flatMap((parent) => {
      const from = centreOf(parent);
      const to = centreOf(item.node.slug);
      const d = from && to ? edgePath(from, to) : "";
      return d ? [{ key: `${parent}>${item.node.slug}`, d }] : [];
    }),
  );
  const editable = depth !== 0;

  function movesFor(slug: string, point: Point): { slug: string; point: Point }[] {
    const computed = placed.some((item) => item.map_x === null || item.map_y === null);
    const others = placed.flatMap((item) => {
      const drawn = layout.positions.get(item.node.slug);
      const needs = computed && item.node.slug !== slug && item.map_x === null;
      return needs && drawn ? [{ slug: item.node.slug, point: clampPoint(drawn) }] : [];
    });
    return [{ slug, point }, ...others];
  }

  function startDrag(event: PointerEvent<HTMLButtonElement>, slug: string): void {
    const point = logicalOf(slug);
    suppressClick.current = false;
    if (!editable || !point) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    const next = { slug, from: { x: event.clientX, y: event.clientY }, point, moved: false };
    dragRef.current = next;
    setDrag(next);
  }

  function moveDrag(event: PointerEvent<HTMLButtonElement>): void {
    const current = dragRef.current;
    if (!current) return;
    const dx = event.clientX - current.from.x;
    const dy = event.clientY - current.from.y;
    if (!current.moved && Math.hypot(dx, dy) < DRAG_SLOP) return;
    const start = layout.positions.get(current.slug);
    if (!start) return;
    // The drawing is left to right on screen; stored x is measured from the reading start edge.
    const point = clampPoint({ x: start.x + (dir === "rtl" ? -dx : dx), y: start.y + dy });
    const next = { ...current, point, moved: true };
    dragRef.current = next;
    setDrag(next);
  }

  function endDrag(): void {
    const current = dragRef.current;
    dragRef.current = null;
    setDrag(null);
    if (!current?.moved) return;
    suppressClick.current = true;
    setNudged({ slug: current.slug, point: current.point });
    onMove(movesFor(current.slug, current.point));
  }

  function nudge(event: KeyboardEvent<HTMLButtonElement>, slug: string): void {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
    const from = logicalOf(slug);
    if (!editable || !step || !from) return;
    event.preventDefault();
    // Arrow keys follow the screen: in a right-to-left page "left" grows the start-edge distance.
    const sign = dir === "rtl" ? -1 : 1;
    const point = clampPoint({ x: from.x + (step[0] ?? 0) * sign * KEY_STEP, y: from.y + (step[1] ?? 0) * KEY_STEP });
    setNudged({ slug, point });
    onMove(movesFor(slug, point));
  }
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
        {placed.map(({ node }) => {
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
                data-draggable={editable || undefined}
                onClick={() => {
                  if (suppressClick.current) {
                    suppressClick.current = false;
                    return;
                  }
                  onSelect(node.slug);
                }}
                onPointerDown={(event) => { startDrag(event, node.slug); }}
                onPointerMove={moveDrag}
                onPointerUp={endDrag}
                onPointerCancel={endDrag}
                onKeyDown={(event) => { nudge(event, node.slug); }}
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
