/** The drawn route (P01): amber trail through a button per node, and the panel for the selected one. */
import type { CSSProperties } from "react";
import { useTranslation } from "react-i18next";
import type { Depth } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./RouteMap.module.css";
import { BOX, routeLayout, trailPath } from "./routeLayout";
import type { RouteNode } from "./routeNodes";

interface RouteMapProps {
  /** Changes with the destination so the trail draws again. */
  pathSlug: string;
  nodes: RouteNode[];
  selected: RouteNode;
  depth: Depth;
  onSelect: (key: string) => void;
}

/** The short name of a node, in the reader's language. */
function useNodeTitle(): (node: RouteNode) => string {
  const { t } = useTranslation("landing");
  const { lang } = useLanguage();
  const join = new Intl.ListFormat(lang, { type: "disjunction" });
  return (node) => {
    if (node.kind === "stop") return node.title[lang];
    if (node.kind === "fork") return join.format(node.alternatives.map((option) => option[lang]));
    return t("picker.goal.title");
  };
}

export function RouteMap({ pathSlug, nodes, selected, depth, onSelect }: RouteMapProps) {
  const { t } = useTranslation("landing");
  const { t: tShared } = useTranslation("design-system");
  const { lang, dir } = useLanguage();
  const title = useNodeTitle();
  const points = routeLayout(nodes.length);
  const trail = trailPath(points);
  const depthName = tShared(`depth.${depth}`);

  const heading = (node: RouteNode): string => (node.kind === "fork" ? t("picker.fork.title") : title(node));
  const body = (node: RouteNode): string => {
    if (node.kind === "goal") return t("picker.goal.body", { depth: depthName });
    if (node.kind === "fork") return t("picker.fork.body", { options: title(node) });
    return t("picker.stepOf", { n: node.step, total: nodes.length - 1 });
  };
  const badge = (node: RouteNode): string => (node.kind === "stop" ? String(node.number) : "");

  return (
    <div className={styles.wrap}>
      <div className={styles.board} role="group" aria-label={t("picker.mapLabel")} style={{ "--board-ratio": `${BOX.width} / ${BOX.height}` } as CSSProperties}>
        <svg
          key={pathSlug}
          className={`${styles.trail} ${dir === "rtl" ? styles.mirror : ""}`}
          viewBox={`0 0 ${BOX.width} ${BOX.height}`}
          preserveAspectRatio="none"
          aria-hidden="true"
          focusable="false"
        >
          <path d={trail} pathLength={1} className={styles.ghost} />
          <path d={trail} pathLength={1} className={styles.drawn} />
        </svg>
        {nodes.map((node, index) => {
          const point = points[index];
          if (!point) return null;
          const isSelected = node.key === selected.key;
          return (
            <button
              key={node.key}
              type="button"
              lang={lang}
              aria-pressed={isSelected}
              className={`${styles.node} ${styles[node.kind]} ${index % 2 === 0 ? styles.atStart : styles.atEnd} ${isSelected ? styles.selected : ""}`}
              style={{
                insetInlineStart: `${(point.x / BOX.width) * 100}%`,
                insetBlockStart: `${(point.y / BOX.height) * 100}%`,
              }}
              onClick={() => {
                onSelect(node.key);
              }}
            >
              <span className={styles.shape} aria-hidden="true">
                <span className={styles.badge}>{node.kind === "goal" ? "⚑" : badge(node)}</span>
              </span>
              <span className={styles.chip}>
                <bdi>{title(node)}</bdi>
              </span>
            </button>
          );
        })}
      </div>
      <div role="status" className={styles.info}>
        <strong className={styles.infoTitle} dir="auto">
          {selected.kind === "stop" ? `${t("picker.stop", { number: selected.number })}: ${title(selected)}` : heading(selected)}
        </strong>
        <span className={styles.infoBody} dir="auto">
          {body(selected)}
        </span>
      </div>
    </div>
  );
}
