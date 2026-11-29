/** One offered level's fields: "About this level" (summary in both languages, hours) and the checklist. Autosaves the whole level 800 ms after the last change, only while every field is valid; a level not saved yet is created by its first valid save. Render with a key per topic and depth. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Field } from "../../design-system";
import { ChecklistEditor } from "./ChecklistEditor";
import styles from "./LevelForm.module.css";
import { levelErrorKey } from "./levelErrors";
import {
  draftOf,
  levelBody,
  levelIsValid,
  MAX_CHECKLIST,
  MAX_HOURS,
  MAX_SUMMARY,
  MIN_HOURS,
  validateLevel,
  type ChecklistDraft,
  type LevelDraft,
  type LevelEdit,
  type PairErrors,
} from "./levelRules";
import { SaveStatus } from "./SaveStatus";
import { useAutosave } from "./useAutosave";
import { usePutLevel } from "./useTopicEditor";

interface LevelFormProps {
  slug: string;
  topic: string;
  level: LevelEdit;
}

export function LevelForm({ slug, topic, level }: LevelFormProps) {
  const { t } = useTranslation("path-editor");
  const put = usePutLevel(slug, topic, level.depth);
  const [draft, setDraft] = useState<LevelDraft>(() => draftOf(level));
  const [touched, setTouched] = useState<ReadonlySet<string>>(new Set());
  const [focusId, setFocusId] = useState<number | null>(null);
  const [nextId, setNextId] = useState(level.checklist.length);
  const { state, schedule } = useAutosave<LevelDraft>(async (value) => {
    await put.mutateAsync(levelBody(value));
  });
  const errors = validateLevel(draft);

  function touch(key: string): void {
    setTouched((current) => new Set(current).add(key));
  }

  function change(next: LevelDraft, key: string): void {
    setDraft(next);
    touch(key);
    schedule(next, levelIsValid(next));
  }

  const text = (key: string, code: string | undefined, max: number) =>
    code && touched.has(key) ? t(`level.errors.text.${code}`, { max }) : undefined;
  const hoursError =
    errors.hours && touched.has("hours")
      ? t(`level.errors.hours.${errors.hours}`, { min: MIN_HOURS, max: MAX_HOURS })
      : undefined;
  const shownChecklist: Record<number, PairErrors> = {};
  for (const line of draft.checklist) {
    const lineErrors = errors.checklist[line.id] ?? {};
    shownChecklist[line.id] = {
      ar: touched.has(`check.${line.id}.ar`) ? lineErrors.ar : undefined,
      en: touched.has(`check.${line.id}.en`) ? lineErrors.en : undefined,
    };
  }

  function addLine(): void {
    if (draft.checklist.length >= MAX_CHECKLIST) return;
    const line: ChecklistDraft = { id: nextId, ar: "", en: "" };
    setNextId(nextId + 1);
    setFocusId(line.id);
    const next = { ...draft, checklist: [...draft.checklist, line] };
    setDraft(next);
    schedule(next, levelIsValid(next));
  }

  return (
    <div className={styles.form}>
      {level.offered ? null : <p className={styles.lead}>{t("level.newLead")}</p>}
      <section className={styles.card} aria-labelledby="level-about">
        <h4 id="level-about" className={styles.heading}>
          <span className={styles.badge} aria-hidden="true">{"1"}</span>
          {t("level.about.title")}
        </h4>
        <div className={styles.summary}>
          <Field
            label={t("level.about.summaryAr")}
            value={draft.summary.ar}
            dir="rtl"
            maxLength={MAX_SUMMARY + 100}
            autoComplete="off"
            error={text("summary.ar", errors.summary.ar, MAX_SUMMARY)}
            onChange={(event) => { change({ ...draft, summary: { ...draft.summary, ar: event.target.value } }, "summary.ar"); }}
            onBlur={() => { touch("summary.ar"); }}
          />
          <Field
            label={t("level.about.summaryEn")}
            value={draft.summary.en}
            dir="ltr"
            maxLength={MAX_SUMMARY + 100}
            autoComplete="off"
            error={text("summary.en", errors.summary.en, MAX_SUMMARY)}
            onChange={(event) => { change({ ...draft, summary: { ...draft.summary, en: event.target.value } }, "summary.en"); }}
            onBlur={() => { touch("summary.en"); }}
          />
          <Field
            label={t("level.about.hours")}
            hint={t("level.about.hoursHint")}
            value={draft.hours}
            dir="ltr"
            inputMode="numeric"
            maxLength={4}
            autoComplete="off"
            error={hoursError}
            onChange={(event) => { change({ ...draft, hours: event.target.value }, "hours"); }}
            onBlur={() => { touch("hours"); }}
          />
        </div>
      </section>
      <section className={styles.card} aria-labelledby="level-finish">
        <h4 id="level-finish" className={styles.heading}>
          <span className={styles.badge} aria-hidden="true">{"2"}</span>
          {t("level.checklist.heading")}
        </h4>
        <ChecklistEditor
          lines={draft.checklist}
          errors={shownChecklist}
          focusId={focusId}
          onChange={(line, lang) => {
            change(
              { ...draft, checklist: draft.checklist.map((item) => (item.id === line.id ? line : item)) },
              `check.${line.id}.${lang}`,
            );
          }}
          onBlur={(id, lang) => { touch(`check.${id}.${lang}`); }}
          onAdd={addLine}
          onRemove={(id) => {
            const next = { ...draft, checklist: draft.checklist.filter((item) => item.id !== id) };
            setDraft(next);
            schedule(next, levelIsValid(next));
          }}
        />
      </section>
      <SaveStatus state={state} />
      {put.isError ? (
        <p role="alert" className={styles.error}>
          {t(levelErrorKey(put.error))}
        </p>
      ) : null}
    </div>
  );
}
