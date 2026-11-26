/** One node of the map: a button with its depth ring, sign (lock, monogram, fork diamond, milestone flag), "Start here" flag and name. */
import { useTranslation } from "react-i18next";
import { useLocalized } from "../../i18n/localized";
import type { MapNodeData } from "./mapTypes";
import styles from "./MapNode.module.css";
import { NodeRing } from "./NodeRing";
import {
  isForkState,
  monogram,
  spokenState,
  type NodeState,
} from "./nodeState";

interface MapNodeProps {
  node: MapNodeData;
  state: NodeState;
  /** Centre of the node on the physical canvas (already mirrored for a right-to-left page). */
  x: number;
  y: number;
  selected: boolean;
  isStart: boolean;
  /** Depths the student completed; leave out for a visitor. */
  completedDepths?: readonly string[];
  mirrored: boolean;
  dir: "ltr" | "rtl";
  /** `pointerType` tells touch (which waits for a possible double tap) from mouse and keyboard. */
  onSelect: (slug: string, pointerType: string) => void;
}

function LockIcon() {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      aria-hidden="true"
    >
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </svg>
  );
}

function ForkIcon() {
  return (
    <svg
      width="26"
      height="26"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      aria-hidden="true"
      className={styles.forkIcon}
    >
      <path d="M12 21v-8M12 13L6 7M12 13l6-6M6 7V3.5M6 7h3.5M18 7V3.5M18 7h-3.5" />
    </svg>
  );
}

function CheckBadge() {
  return (
    <span className={styles.check} aria-hidden="true">
      <svg
        width="14"
        height="14"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M5 12l5 5 9-10" />
      </svg>
    </span>
  );
}

function FlagIcon() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M6 21V4M6 4h11l-2.5 4L17 12H6" />
    </svg>
  );
}

/** The sign inside the node's circle. */
function Sign({ node, state }: { node: MapNodeData; state: NodeState }) {
  if (isForkState(state)) return <ForkIcon />;
  if (state === "milestone") return <FlagIcon />;
  if (state === "locked") return <LockIcon />;
  return (
    <span dir="ltr" className={styles.mono}>
      {monogram(node.short_title.en)}
    </span>
  );
}

export function MapNode({
  node,
  state,
  x,
  y,
  selected,
  isStart,
  completedDepths,
  mirrored,
  dir,
  onSelect,
}: MapNodeProps) {
  const { t } = useTranslation();
  const title = useLocalized(node.title);
  const shortTitle = useLocalized(node.short_title);
  const label = t("roadmap-map:nodeLabel", {
    title,
    state: t(`roadmap-map:state.${spokenState(state)}`),
  });
  return (
    <div
      className={styles.node}
      data-cx={x}
      data-cy={y}
      style={{ insetInlineStart: x - 70, insetBlockStart: y - 44 }}
    >
      <button
        type="button"
        className={styles.button}
        dir={dir}
        data-node={node.slug}
        aria-current={selected || undefined}
        onClick={(event) => {
          onSelect(node.slug, (event.nativeEvent as PointerEvent).pointerType);
        }}
      >
        {isForkState(state) || state === "milestone" ? null : (
          <NodeRing
            availableLevels={node.available_levels}
            completedDepths={completedDepths}
            mirrored={mirrored}
          />
        )}
        <span className="visually-hidden">
          {isStart ? t("roadmap-map:nodeLabelStart", { label }) : label}
        </span>
        <span
          className={`${styles.inner} ${styles[state] ?? ""}`}
          aria-hidden="true"
        >
          <Sign node={node} state={state} />
        </span>
        {state === "done" ? <CheckBadge /> : null}
        {selected ? (
          <span className={styles.selected} aria-hidden="true" />
        ) : null}
        {isStart ? (
          <span className={styles.flag} aria-hidden="true">
            {t("roadmap-map:startHere")}
          </span>
        ) : null}
      </button>
      <span className={styles.name} dir={dir} aria-hidden="true">
        {shortTitle}
      </span>
    </div>
  );
}
