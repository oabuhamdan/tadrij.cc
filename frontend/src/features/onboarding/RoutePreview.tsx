/** A small drawing of the path's map (S01 step 5): dotted edges, start node, forks as diamonds, milestones as flags. */
import { useTranslation } from "react-i18next";
import type { MapNodeData } from "../roadmap-map/mapTypes";
import { useLanguage } from "../../i18n/useLanguage";
import { PREVIEW_HEIGHT, PREVIEW_WIDTH, previewLayout } from "./previewLayout";
import styles from "./RoutePreview.module.css";

const NODE = 7;

/** A dotted edge curve between two preview node centres. */
function curve(from: { x: number; y: number }, to: { x: number; y: number }) {
  const middle = (from.x + to.x) / 2;
  return `M${from.x} ${from.y} C${middle} ${from.y} ${middle} ${to.y} ${to.x} ${to.y}`;
}

function Shape({
  kind,
  x,
  y,
}: {
  kind: MapNodeData["kind"];
  x: number;
  y: number;
}) {
  if (kind === "fork")
    return (
      <path
        className={styles.fork}
        d={`M${x} ${y - NODE - 2} L${x + NODE + 2} ${y} L${x} ${y + NODE + 2} L${x - NODE - 2} ${y} Z`}
      />
    );
  if (kind === "milestone")
    return (
      <path
        className={styles.milestone}
        d={`M${x - 4} ${y + NODE} V${y - NODE} H${x + 8} L${x + 4} ${y - 2} L${x + 8} ${y + 3} H${x - 4}`}
      />
    );
  return <circle className={styles.topic} cx={x} cy={y} r={NODE} />;
}

export function RoutePreview({
  nodes,
  topicCount,
}: {
  nodes: readonly MapNodeData[];
  topicCount: number;
}) {
  const { t } = useTranslation("onboarding");
  const { dir } = useLanguage();
  const points = previewLayout(nodes, dir);
  return (
    <div className={styles.card}>
      <svg
        role="img"
        aria-label={t("suggestion.preview", { count: topicCount })}
        viewBox={`0 0 ${PREVIEW_WIDTH} ${PREVIEW_HEIGHT}`}
        className={styles.svg}
      >
        {nodes.flatMap((node) =>
          node.comes_after.flatMap((before) => {
            const from = points.get(before);
            const to = points.get(node.slug);
            if (!from || !to) return [];
            return [
              <path
                key={`${before}-${node.slug}`}
                className={styles.edge}
                d={curve(from, to)}
              />,
            ];
          }),
        )}
        {nodes.map((node) => {
          const point = points.get(node.slug);
          if (!point) return null;
          const start = node.comes_after.length === 0;
          return (
            <g key={node.slug}>
              {start ? (
                <circle
                  className={styles.start}
                  cx={point.x}
                  cy={point.y}
                  r={NODE + 5}
                />
              ) : null}
              <Shape kind={node.kind} x={point.x} y={point.y} />
              {start ? (
                <text
                  className={styles.label}
                  x={point.x}
                  y={Math.min(point.y + NODE + 18, PREVIEW_HEIGHT - 3)}
                  textAnchor="middle"
                >
                  {t("suggestion.startHere")}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
}
