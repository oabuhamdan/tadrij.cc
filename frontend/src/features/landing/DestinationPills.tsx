/** The destination pills (P01): a radio group of live paths; arrow keys follow the reading direction. */
import { useRef, type KeyboardEvent } from "react";
import { depthAfterKey } from "../../design-system/depth";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./DestinationPills.module.css";

interface Option {
  slug: string;
  label: string;
}

interface DestinationPillsProps {
  label: string;
  options: Option[];
  value: string;
  onChange: (slug: string) => void;
}

export function DestinationPills({ label, options, value, onChange }: DestinationPillsProps) {
  const { dir } = useLanguage();
  const radios = useRef<(HTMLButtonElement | null)[]>([]);
  const current = options.findIndex((option) => option.slug === value);

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const next = depthAfterKey(event.key, current, dir, [], options.length);
    if (next === null) return;
    event.preventDefault();
    radios.current[next]?.focus();
    const option = options[next];
    if (option && option.slug !== value) onChange(option.slug);
  };

  return (
    <div role="radiogroup" aria-label={label} className={styles.group}>
      {options.map((option, index) => {
        const checked = option.slug === value;
        return (
          <button
            key={option.slug}
            ref={(element) => {
              radios.current[index] = element;
            }}
            type="button"
            role="radio"
            aria-checked={checked}
            tabIndex={checked ? 0 : -1}
            className={`${styles.pill} ${checked ? styles.checked : ""}`}
            onKeyDown={onKeyDown}
            onClick={() => {
              if (!checked) onChange(option.slug);
            }}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}
