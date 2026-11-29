/** One text in both languages: an Arabic and an English field side by side, each with its own error. Used for every bilingual text of the resource form. */
import { useTranslation } from "react-i18next";
import { Field } from "../../design-system";
import styles from "./PairFields.module.css";
import type { Pair } from "./resourceRules";

interface PairFieldsProps {
  /** The text's name, e.g. "Title"; the language is appended to each field's label. */
  label: string;
  /** Ids of the two fields are `<id>-ar` and `<id>-en`. */
  id: string;
  value: Pair;
  /** `textarea` for a paragraph, otherwise one line. */
  multiline?: boolean;
  rows?: number;
  hint?: string;
  maxLength: number;
  /** Translated error per language, already limited to what the owner may see. */
  errors: Partial<Record<keyof Pair, string>>;
  onChange: (value: Pair) => void;
  onTouch: (lang: keyof Pair) => void;
}

export function PairFields({ label, id, value, multiline, rows, hint, maxLength, errors, onChange, onTouch }: PairFieldsProps) {
  const { t } = useTranslation("path-editor");
  const shared = (lang: keyof Pair) => ({
    id: `${id}-${lang}`,
    label: t(`resource.lang.${lang}`, { label }),
    dir: lang === "ar" ? ("rtl" as const) : ("ltr" as const),
    value: value[lang],
    error: errors[lang],
    maxLength: maxLength + 100,
    onBlur: () => { onTouch(lang); },
  });
  return (
    <div className={styles.pair}>
      {(["ar", "en"] as const).map((lang) =>
        multiline ? (
          <Field
            key={lang}
            as="textarea"
            rows={rows ?? 3}
            hint={lang === "ar" ? hint : undefined}
            {...shared(lang)}
            onChange={(event) => { onChange({ ...value, [lang]: event.target.value }); }}
          />
        ) : (
          <Field
            key={lang}
            autoComplete="off"
            hint={lang === "ar" ? hint : undefined}
            {...shared(lang)}
            onChange={(event) => { onChange({ ...value, [lang]: event.target.value }); }}
          />
        ),
      )}
    </div>
  );
}
