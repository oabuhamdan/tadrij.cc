/** "This level is available to students" switch (design O03): a role=switch button; its title says what students see now. */
import { useTranslation } from "react-i18next";
import styles from "./OfferSwitch.module.css";

interface OfferSwitchProps {
  offered: boolean;
  onToggle: () => void;
}

export function OfferSwitch({ offered, onToggle }: OfferSwitchProps) {
  const { t } = useTranslation("path-editor");
  return (
    <div className={`${styles.bar} ${offered ? styles.on : ""}`}>
      <span className={styles.text}>
        <strong>{t(offered ? "level.offer.on" : "level.offer.off")}</strong>
        <span className={styles.hint}>{t("level.offer.hint")}</span>
      </span>
      <button
        type="button"
        role="switch"
        aria-checked={offered}
        aria-label={t("level.offer.label")}
        className={styles.track}
        onClick={onToggle}
      >
        <span className={styles.thumb} />
      </button>
    </div>
  );
}
