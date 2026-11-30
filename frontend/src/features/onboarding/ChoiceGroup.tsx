/**
 * A radiogroup of cards (S01 goal, experience and depth questions): one checked card, roving
 * tabindex, arrow keys follow the screen so ArrowLeft goes to the next card in Arabic.
 */
import { useRef, type KeyboardEvent, type ReactNode } from "react";
import { depthAfterKey } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ChoiceGroup.module.css";

interface ChoiceGroupProps<V extends string> {
  label: string;
  options: readonly V[];
  value: V | null;
  onChange: (value: V) => void;
  /** "grid" two columns (goals), "list" one column. */
  layout: "grid" | "list";
  renderOption: (option: V) => ReactNode;
}

/** Cards as radios; picking or arrowing onto a card selects it. */
export function ChoiceGroup<V extends string>({
  label,
  options,
  value,
  onChange,
  layout,
  renderOption,
}: ChoiceGroupProps<V>) {
  const { dir } = useLanguage();
  const radios = useRef<(HTMLButtonElement | null)[]>([]);

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const from = radios.current.indexOf(event.currentTarget);
    const next = depthAfterKey(event.key, from, dir, [], options.length);
    if (next === null) return;
    event.preventDefault();
    const option = options[next];
    if (option === undefined) return;
    radios.current[next]?.focus();
    onChange(option);
  };

  const tabbable = value !== null && options.includes(value) ? value : options[0];
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className={layout === "grid" ? styles.grid : styles.list}
    >
      {options.map((option, index) => {
        const checked = option === value;
        return (
          <button
            key={option}
            ref={(element) => {
              radios.current[index] = element;
            }}
            type="button"
            role="radio"
            aria-checked={checked}
            tabIndex={option === tabbable ? 0 : -1}
            className={`${styles.card} ${checked ? styles.checked : ""}`}
            onKeyDown={onKeyDown}
            onClick={() => {
              onChange(option);
            }}
          >
            {renderOption(option)}
          </button>
        );
      })}
    </div>
  );
}
