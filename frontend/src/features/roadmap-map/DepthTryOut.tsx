/** "How deep do you want to go?": the shared depth switch with the path's hours at each depth. Visitor try-out only; the choice lives in the address and nothing is saved. */
import { useTranslation } from "react-i18next";
import { DEPTHS, DepthSwitch, type Depth } from "../../design-system";
import type { PathMapData } from "./mapTypes";
import styles from "./DepthTryOut.module.css";

interface DepthTryOutProps {
  hours: PathMapData["hours"];
  depth: Depth;
  onChange: (depth: Depth) => void;
}

export function DepthTryOut({ hours, depth, onChange }: DepthTryOutProps) {
  const { t } = useTranslation();
  const label = t("roadmap-map:depth.label");
  return (
    <div className={styles.block}>
      <span className={styles.label}>{label}</span>
      <DepthSwitch value={depth} onChange={onChange} label={label} />
      <ul className={styles.hours}>
        {DEPTHS.map((name) => (
          <li
            key={name}
            className={name === depth ? styles.current : undefined}
          >
            <span className="visually-hidden">
              {t(`design-system:depth.${name}`)}:{" "}
            </span>
            {t("roadmap-map:depth.hours", { count: hours[name] })}
          </li>
        ))}
      </ul>
    </div>
  );
}
