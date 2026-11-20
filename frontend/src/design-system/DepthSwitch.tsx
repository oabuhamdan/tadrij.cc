/**
 * The depth switch (`Main.dc.html` radiogroup "العمق"): three radios Essentials, Practitioner,
 * Mastery, each with stripes up to its depth in amber. Controlled: the screen saves the choice.
 * Keyboard per the ARIA radio pattern with a roving tabindex; left and right follow the screen,
 * so in Arabic ArrowLeft moves to the next depth.
 */
import { useRef, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../i18n/useLanguage";
import { DEPTHS, depthAfterKey, type Depth } from "./depth";
import styles from "./DepthSwitch.module.css";

interface DepthSwitchProps {
  value: Depth;
  onChange: (depth: Depth) => void;
  /** The group's accessible name; "Depth" by default. */
  label?: string;
  /** Depths the path does not offer yet: shown, not selectable. */
  disabledDepths?: readonly Depth[];
}

/** One radio per depth; arrow keys move the selection and the focus together. */
export function DepthSwitch({ value, onChange, label, disabledDepths = [] }: DepthSwitchProps) {
  const { t } = useTranslation();
  const { dir } = useLanguage();
  const radios = useRef<(HTMLButtonElement | null)[]>([]);
  const disabled = DEPTHS.flatMap((depth, index) => (disabledDepths.includes(depth) ? [index] : []));

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    // Step from the radio that has focus, not from `value`: focus moves synchronously, the prop only
    // after the parent renders, so two quick presses would otherwise step once.
    const from = radios.current.indexOf(event.currentTarget);
    const next = depthAfterKey(event.key, from, dir, disabled);
    if (next === null) return;
    event.preventDefault();
    const depth = DEPTHS[next];
    if (!depth) return;
    radios.current[next]?.focus();
    if (depth !== DEPTHS[from]) onChange(depth);
  };

  return (
    <div role="radiogroup" aria-label={label ?? t("design-system:depth.label")} className={styles.group}>
      {DEPTHS.map((depth, index) => {
        const checked = depth === value;
        const off = disabled.includes(index);
        return (
          <button
            key={depth}
            ref={(element) => {
              radios.current[index] = element;
            }}
            type="button"
            role="radio"
            aria-checked={checked}
            aria-disabled={off || undefined}
            tabIndex={checked ? 0 : -1}
            className={`${styles.radio} ${checked ? styles.checked : ""}`}
            onKeyDown={onKeyDown}
            onClick={() => {
              if (!off && !checked) onChange(depth);
            }}
          >
            <span className={styles.stripes} aria-hidden="true">
              {DEPTHS.map((stripe, stripeIndex) => (
                <span key={stripe} className={`${styles.stripe} ${stripeIndex <= index ? styles.stripeOn : ""}`} />
              ))}
            </span>
            {t(`design-system:depth.${depth}`)}
          </button>
        );
      })}
    </div>
  );
}
