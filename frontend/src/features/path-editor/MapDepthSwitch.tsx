/** Which depth the owner's map shows and edits: the base layout, or one of the three depths (depth-maps). A radio group, arrow keys move between the choices. */
import { useTranslation } from "react-i18next";
import styles from "./MapDepthSwitch.module.css";
import type { MapDepth } from "./depthPlacement";

const CHOICES: readonly MapDepth[] = [0, 1, 2, 3];
const DEPTH_KEYS = ["", "essentials", "practitioner", "mastery"] as const;

interface MapDepthSwitchProps {
  value: MapDepth;
  onChange: (depth: MapDepth) => void;
}

export function MapDepthSwitch({ value, onChange }: MapDepthSwitchProps) {
  const { t } = useTranslation("path-editor");
  const { t: common } = useTranslation();
  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{t("depthMap.label")}</legend>
      {CHOICES.map((depth) => (
        <label key={depth} className={`${styles.choice} ${depth === value ? styles.on : ""}`}>
          <input
            type="radio"
            name="map-depth"
            className={styles.input}
            checked={depth === value}
            onChange={() => {
              onChange(depth);
            }}
          />
          {depth === 0 ? t("depthMap.base") : common(`design-system:depth.${DEPTH_KEYS[depth]}`)}
        </label>
      ))}
    </fieldset>
  );
}
