/** "Zoom in", "Zoom out" and "Fit" buttons of the map (44 px targets); each disables at its limit. */
import { useTranslation } from "react-i18next";
import styles from "./ZoomControls.module.css";

interface ZoomControlsProps {
  canZoomIn: boolean;
  canZoomOut: boolean;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onFit: () => void;
}

function FitIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
    </svg>
  );
}

export function ZoomControls({
  canZoomIn,
  canZoomOut,
  onZoomIn,
  onZoomOut,
  onFit,
}: ZoomControlsProps) {
  const { t } = useTranslation();
  return (
    <div
      className={styles.group}
      role="group"
      aria-label={t("roadmap-map:zoom.label")}
    >
      <button
        type="button"
        className={styles.button}
        aria-label={t("roadmap-map:zoom.in")}
        disabled={!canZoomIn}
        onClick={onZoomIn}
      >
        {"+"}
      </button>
      <button
        type="button"
        className={styles.button}
        aria-label={t("roadmap-map:zoom.out")}
        disabled={!canZoomOut}
        onClick={onZoomOut}
      >
        {"−"}
      </button>
      <button
        type="button"
        className={styles.button}
        aria-label={t("roadmap-map:zoom.fit")}
        onClick={onFit}
      >
        <FitIcon />
      </button>
    </div>
  );
}
