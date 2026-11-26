/** The percent of the path done toward the target depth, with the bar's `progressbar` role (design: `RoadmapMap` student bar). */
import { useTranslation } from "react-i18next";
import type { Depth } from "../../design-system";
import styles from "./ProgressBar.module.css";

interface ProgressBarProps {
  percent: number;
  target: Depth;
}

export function ProgressBar({ percent, target }: ProgressBarProps) {
  const { t } = useTranslation();
  return (
    <div className={styles.block}>
      <div className={styles.line}>
        <strong className={styles.percent}>{`${percent}%`}</strong>
        <span className={styles.toward}>
          {t("my-roadmap:progress.toward", {
            depth: t(`design-system:depth.${target}`),
          })}
        </span>
      </div>
      <div
        role="progressbar"
        aria-label={t("my-roadmap:progress.label")}
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        className={styles.track}
      >
        <div className={styles.fill} style={{ inlineSize: `${percent}%` }} />
      </div>
    </div>
  );
}
