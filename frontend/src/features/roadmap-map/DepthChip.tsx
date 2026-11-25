/** Phone only (design M02): a chip "Depth: <name>" that opens the same try-out depth switch in a popover. Escape or a tap outside closes it. */
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Depth } from "../../design-system";
import { DepthTryOut } from "./DepthTryOut";
import styles from "./DepthChip.module.css";
import type { PathMapData } from "./mapTypes";

interface DepthChipProps {
  hours: PathMapData["hours"];
  depth: Depth;
  onChange: (depth: Depth) => void;
}

export function DepthChip({ hours, depth, onChange }: DepthChipProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const chip = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setOpen(false);
      chip.current?.focus();
    };
    const onPointer = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open]);

  return (
    <div ref={root} className={styles.root}>
      <button
        ref={chip}
        type="button"
        className={styles.chip}
        aria-expanded={open}
        aria-controls="depth-popover"
        onClick={() => {
          setOpen(!open);
        }}
      >
        {t("roadmap-map:depthChip.label", {
          depth: t(`design-system:depth.${depth}`),
        })}
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.4"
          aria-hidden="true"
        >
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {open ? (
        <div
          id="depth-popover"
          role="group"
          aria-label={t("roadmap-map:depthChip.menu")}
          className={styles.popover}
        >
          <DepthTryOut hours={hours} depth={depth} onChange={onChange} />
        </div>
      ) : null}
    </div>
  );
}
