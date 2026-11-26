/**
 * Under the open level of an unlocked topic: "Mark this level complete", or "You completed this
 * level" with Undo, then "Go deeper" when the next level is written (design `n_unlock`, panel of
 * RoadmapMap). A level can only be completed after the one before it. After completing, focus
 * moves to the done row so keyboard users keep their place.
 */
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Button, DEPTHS, type Depth } from "../../design-system";
import type { LevelFooterContext } from "../roadmap-map/studentExtras";
import styles from "./LevelActions.module.css";
import type { Unlocking } from "./useUnlocking";

interface LevelActionsProps extends LevelFooterContext {
  topic: string;
  completedDepths: readonly string[];
  unlocking: Unlocking;
}

export function LevelActions({
  topic,
  level,
  available,
  onLevel,
  completedDepths,
  unlocking,
}: LevelActionsProps) {
  const { t } = useTranslation();
  const doneRow = useRef<HTMLDivElement>(null);
  const justCompleted = useRef(false);
  const depth = level.depth;
  const index = DEPTHS.indexOf(depth);
  const done = completedDepths.includes(depth);
  const previous = DEPTHS[index - 1];
  const ready = previous === undefined || completedDepths.includes(previous);
  const next: Depth | undefined = DEPTHS[index + 1];
  const showDeeper = done && next !== undefined && index + 1 < available;

  useEffect(() => {
    if (done && justCompleted.current) {
      justCompleted.current = false;
      doneRow.current?.focus();
    }
  }, [done]);

  return (
    <div className={styles.actions}>
      {!done && ready ? (
        <Button
          variant="primary"
          size="lg"
          disabled={unlocking.busy}
          onClick={() => {
            justCompleted.current = true;
            void unlocking.complete(topic, depth);
          }}
        >
          {t("my-roadmap:complete.button")}
        </Button>
      ) : null}
      {!done && !ready ? (
        <p className={styles.hint}>{t("my-roadmap:complete.previous")}</p>
      ) : null}
      {done ? (
        <div ref={doneRow} tabIndex={-1} className={styles.done}>
          <strong>{t("my-roadmap:levelDone")}</strong>
          <button
            type="button"
            className={styles.undo}
            disabled={unlocking.busy}
            onClick={() => {
              void unlocking.undo(topic, depth);
            }}
          >
            {t("my-roadmap:undo.label")}
          </button>
        </div>
      ) : null}
      {showDeeper ? (
        <button
          type="button"
          className={styles.deeper}
          onClick={() => {
            onLevel(next);
          }}
        >
          {t("my-roadmap:deeper", { depth: t(`design-system:depth.${next}`) })}
        </button>
      ) : null}
    </div>
  );
}
