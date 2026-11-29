/** "To finish this level" (design O03): up to 10 bilingual lines the student ticks off; add and remove, errors shown once a line is touched. */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Button, Field } from "../../design-system";
import styles from "./ChecklistEditor.module.css";
import {
  MAX_CHECKLIST,
  MAX_CHECKLIST_LINE,
  type ChecklistDraft,
  type PairErrors,
} from "./levelRules";

interface ChecklistEditorProps {
  lines: readonly ChecklistDraft[];
  /** Errors per line id, already limited to the lines the owner touched. */
  errors: Readonly<Record<number, PairErrors>>;
  /** The id of a line just added: its Arabic field takes focus. */
  focusId: number | null;
  onChange: (line: ChecklistDraft, lang: "ar" | "en") => void;
  onBlur: (id: number, lang: "ar" | "en") => void;
  onAdd: () => void;
  onRemove: (id: number) => void;
}

const fieldId = (id: number, lang: "ar" | "en") => `check-${id}-${lang}`;

export function ChecklistEditor({ lines, errors, focusId, onChange, onBlur, onAdd, onRemove }: ChecklistEditorProps) {
  const { t } = useTranslation("path-editor");
  useEffect(() => {
    if (focusId !== null) document.getElementById(fieldId(focusId, "ar"))?.focus();
  }, [focusId]);
  const full = lines.length >= MAX_CHECKLIST;
  return (
    <div className={styles.block}>
      <div className={styles.head}>
        <Button variant="secondary" size="sm" disabled={full} onClick={onAdd}>
          {t("level.checklist.add")}
        </Button>
      </div>
      {full ? <p className={styles.note}>{t("level.checklist.full", { max: MAX_CHECKLIST })}</p> : null}
      {lines.length === 0 ? (
        <p className={styles.empty}>{t("level.checklist.empty")}</p>
      ) : (
        <ul className={styles.list} aria-label={t("level.checklist.heading")}>
          {lines.map((line, index) => {
            const lineErrors = errors[line.id] ?? {};
            const message = (lang: "ar" | "en") => {
              const code = lineErrors[lang];
              return code ? t(`level.errors.text.${code}`, { max: MAX_CHECKLIST_LINE }) : undefined;
            };
            return (
              <li key={line.id} className={styles.line}>
                <div className={styles.fields} role="group" aria-label={t("level.checklist.lineLabel", { n: index + 1 })}>
                  <Field
                    id={fieldId(line.id, "ar")}
                    label={t("level.checklist.ar")}
                    value={line.ar}
                    dir="rtl"
                    maxLength={MAX_CHECKLIST_LINE + 100}
                    autoComplete="off"
                    error={message("ar")}
                    onChange={(event) => { onChange({ ...line, ar: event.target.value }, "ar"); }}
                    onBlur={() => { onBlur(line.id, "ar"); }}
                  />
                  <Field
                    id={fieldId(line.id, "en")}
                    label={t("level.checklist.en")}
                    value={line.en}
                    dir="ltr"
                    maxLength={MAX_CHECKLIST_LINE + 100}
                    autoComplete="off"
                    error={message("en")}
                    onChange={(event) => { onChange({ ...line, en: event.target.value }, "en"); }}
                    onBlur={() => { onBlur(line.id, "en"); }}
                  />
                </div>
                <button
                  type="button"
                  className={styles.remove}
                  aria-label={t("level.checklist.remove", { n: index + 1 })}
                  onClick={() => { onRemove(line.id); }}
                >
                  {"×"}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
