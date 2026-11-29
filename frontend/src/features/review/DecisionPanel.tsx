/** The owner's answer to the open suggestion (design O06): the reason field with quick notes, four answers with their keys, and decline. */
import { useTranslation } from "react-i18next";
import { Alert, Button, Field } from "../../design-system";
import styles from "./DecisionPanel.module.css";
import { focusNote, NOTE_ID, NOTE_MAX, type ReviewDecision } from "./reviewTypes";
import type { DecisionFlow } from "./useDecisionFlow";

const ANSWERS: readonly {
  decision: ReviewDecision;
  key: string;
  variant: "primary" | "secondary";
}[] = [
  { decision: "accept", key: "1", variant: "primary" },
  { decision: "request_changes", key: "2", variant: "secondary" },
  { decision: "duplicate", key: "3", variant: "secondary" },
  { decision: "snooze", key: "H", variant: "secondary" },
];

const QUICK_NOTES = ["thanks", "alternative", "link"] as const;

export function DecisionPanel({ flow }: { flow: DecisionFlow }) {
  const { t } = useTranslation("review");
  const { note, pending } = flow;

  return (
    <div className={styles.panel}>
      {flow.handled ? (
        <Alert tone="warning" title={t("decide.handled")}>
          {t("decide.handledBody")}
        </Alert>
      ) : null}
      <Field
        as="textarea"
        id={NOTE_ID}
        name="note"
        label={t("decide.noteLabel")}
        placeholder={t("decide.notePlaceholder")}
        rows={2}
        maxLength={NOTE_MAX}
        value={note}
        readOnly={pending}
        error={flow.noteMissing ? t("decide.noteRequired") : undefined}
        hint={`${t("decide.noteHint")} ${t("decide.counter", { count: note.length, max: NOTE_MAX })}`}
        onChange={(event) => {
          flow.changeNote(event.target.value);
        }}
      />
      <div className={styles.quick}>
        {QUICK_NOTES.map((name) => (
          <button
            key={name}
            type="button"
            className={styles.chip}
            disabled={pending}
            onClick={() => {
              flow.changeNote(t(`decide.quick.${name}`));
              focusNote();
            }}
          >
            {t(`decide.quick.${name}`)}
          </button>
        ))}
      </div>
      <div className={styles.answers}>
        {ANSWERS.map(({ decision, key, variant }) => (
          <Button
            key={decision}
            variant={variant}
            size="lg"
            className={styles.answer}
            disabled={pending}
            aria-keyshortcuts={key}
            onClick={() => {
              flow.answer(decision);
            }}
          >
            {t(`decide.${decision}`)}
            <kbd className={styles.kbd}>{key}</kbd>
          </Button>
        ))}
      </div>
      <Button
        variant="danger-text"
        size="md"
        className={styles.decline}
        disabled={pending}
        onClick={() => {
          flow.answer("decline");
        }}
      >
        {t("decide.decline")}
      </Button>
    </div>
  );
}
