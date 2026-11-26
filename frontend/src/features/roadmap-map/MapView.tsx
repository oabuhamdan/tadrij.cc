/**
 * The drawn map in a box you can zoom and pan: "comes after" lines and the nodes at their stored
 * (or, on a phone, computed vertical) positions. The canvas is always laid out left to right;
 * nodes are mirrored by reading direction so the trail starts top-right in Arabic. Zoom and pan
 * are `useViewport`; the phone adds a floating "Start with <first topic>" button.
 */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useLocalized } from "../../i18n/localized";
import { edgePath } from "./edges";
import { physicalX, positionsOf } from "./layout";
import type { MapNodeData } from "./mapTypes";
import styles from "./MapView.module.css";
import { MapNode } from "./MapNode";
import { startNodeSlug, visitorState, type NodeState } from "./nodeState";
import { useTouchSelect } from "./useTouchSelect";
import { useViewport } from "./useViewport";
import { ZoomControls } from "./ZoomControls";

interface MapViewProps {
  pathSlug: string;
  nodes: readonly MapNodeData[];
  selected: string | null;
  phone: boolean;
  onSelect: (slug: string) => void;
  /** A student's state per node slug; leave out for the visitor's map (with its "Start here" flag). */
  nodeStates?: ReadonlyMap<string, NodeState>;
  /** The depths a student completed per node slug, for the ring fill. */
  completedDepths?: ReadonlyMap<string, readonly string[]>;
}

export function MapView({
  pathSlug,
  nodes,
  selected,
  phone,
  onSelect,
  nodeStates,
  completedDepths,
}: MapViewProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const layout = positionsOf(nodes, phone);
  const start = startNodeSlug(nodes);
  const startNode = nodes.find((node) => node.slug === start);
  const startTitle = useLocalized(startNode?.title ?? { ar: "", en: "" });
  const mirrored = dir === "rtl";
  const centreOf = (slug: string | null) => {
    const point = slug ? layout.positions.get(slug) : undefined;
    return point
      ? { x: physicalX(point.x, dir, layout.width), y: point.y }
      : null;
  };

  const touch = useTouchSelect(onSelect);
  const { attach, controls: viewport } = useViewport({
    content: { width: layout.width, height: layout.height },
    resetKey: `${pathSlug}:${phone ? "phone" : "desktop"}:${dir}`,
    phone,
    start: centreOf(start),
    onDoubleTap: touch.cancel,
  });

  const selectedCentre = centreOf(selected);
  const { centerOnPoint } = viewport;
  const viewWidth = viewport.viewSize.width;
  useEffect(() => {
    if (!selectedCentre || phone || viewWidth === 0) return;
    centerOnPoint(selectedCentre);
    // Recentre when the topic changes or the panel resizes the box, not on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected, phone, viewWidth]);

  const edges = nodes.flatMap((node) =>
    node.comes_after.flatMap((afterSlug) => {
      const from = centreOf(afterSlug);
      const to = centreOf(node.slug);
      if (!from || !to) return [];
      const d = edgePath(from, to);
      return d ? [{ key: `${afterSlug}>${node.slug}`, d }] : [];
    }),
  );

  const { x, y, scale } = viewport.viewport;
  return (
    <div
      ref={attach}
      className={`${styles.viewport} ${phone ? styles.phone : ""}`}
      role="region"
      // A focusable region is how a keyboard user reaches the map's arrow and +/- keys.
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      aria-label={t("roadmap-map:mapLabel")}
      aria-describedby="map-keys"
      {...viewport.handlers}
    >
      <span id="map-keys" className="visually-hidden">
        {t("roadmap-map:keyboardHelp")}
      </span>
      <div className={styles.stage} dir="ltr">
        <div
          className={`${styles.canvas} ${viewport.smooth ? styles.smooth : ""}`}
          style={{
            inlineSize: layout.width,
            blockSize: layout.height,
            transform: `translate(${x}px, ${y}px) scale(${scale})`,
          }}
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
            const centre = centreOf(node.slug);
            if (!centre) return null;
            return (
              <MapNode
                key={node.slug}
                node={node}
                state={nodeStates?.get(node.slug) ?? visitorState(node)}
                x={centre.x}
                y={centre.y}
                selected={selected === node.slug}
                isStart={!nodeStates && start === node.slug}
                completedDepths={completedDepths?.get(node.slug)}
                mirrored={mirrored}
                dir={dir}
                onSelect={touch.select}
              />
            );
          })}
        </div>
      </div>
      {selected === null ? (
        <div className={styles.hintRow}>
          <span className={styles.hint}>
            {t(phone ? "roadmap-map:hintPhone" : "roadmap-map:hint")}
          </span>
        </div>
      ) : null}
      <ZoomControls
        canZoomIn={viewport.canZoomIn}
        canZoomOut={viewport.canZoomOut}
        onZoomIn={viewport.zoomIn}
        onZoomOut={viewport.zoomOut}
        onFit={viewport.fitAll}
      />
      {phone && startNode && !nodeStates ? (
        <div className={styles.startRow}>
          <Button
            variant="primary"
            size="lg"
            arrow
            className={styles.startButton}
            onClick={viewport.goToStart}
          >
            {t("roadmap-map:startWith", { topic: startTitle })}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
