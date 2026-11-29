/** The session form of O05: schedules a new session, and (prefilled, in a dialog) edits one. */
import { useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Alert, Button, Field } from "../../design-system";
import { useLocalized } from "../../i18n/localized";
import styles from "./ScheduleForm.module.css";
import {
  DURATIONS,
  PLATFORMS,
  missingFields,
  type FormField,
  type FormValues,
} from "./scheduleForm";
import type { SubmitErrors } from "./submitErrors";
import type { TopicOption } from "./useOwnerLive";

interface ScheduleFormProps {
  initial: FormValues;
  topics: readonly TopicOption[];
  submitLabel: string;
  pendingLabel: string;
  pending: boolean;
  /** What the last request answered with; cleared by the next submit. */
  errors: SubmitErrors | null;
  onSubmit: (values: FormValues) => void;
  /** Buttons beside the submit button (cancel session, close). */
  extra?: ReactNode;
}

/** The options of one topic: the whole topic, then each written level. */
function TopicChoices({ topic }: { topic: TopicOption }) {
  const { t } = useTranslation("owner-live");
  const title = useLocalized(topic.title);
  return (
    <>
      <option value={topic.slug}>
        {t("form.optionTopic", { topic: title })}
      </option>
      {topic.levels.map((level) => (
        <option key={level} value={`${topic.slug}:${level}`}>
          {t("form.optionLevel", {
            topic: title,
            level: t(`design-system:depth.${level}`),
          })}
        </option>
      ))}
    </>
  );
}

/** Title, topic and level, start, duration, platform and link; validates required fields before submitting. */
export function ScheduleForm({
  initial,
  topics,
  submitLabel,
  pendingLabel,
  pending,
  errors,
  onSubmit,
  extra,
}: ScheduleFormProps) {
  const { t } = useTranslation("owner-live");
  const [values, setValues] = useState(initial);
  const [missing, setMissing] = useState<readonly FormField[]>([]);
  const durations = DURATIONS.some(
    (minutes) => String(minutes) === values.duration,
  )
    ? DURATIONS
    : [...DURATIONS, Number(values.duration)].sort((a, b) => a - b);

  const set = <K extends keyof FormValues>(key: K, value: FormValues[K]) => {
    setValues((previous) => ({ ...previous, [key]: value }));
  };
  const messageFor = (field: FormField): string | undefined => {
    if (missing.includes(field)) return t("app:fieldErrors.missing");
    const key = errors?.fields[field];
    return key ? t(key) : undefined;
  };

  function submit(event: FormEvent): void {
    event.preventDefault();
    const empty = missingFields(values);
    setMissing(empty);
    if (empty.length === 0) onSubmit(values);
  }

  return (
    <form className={styles.form} onSubmit={submit} noValidate>
      <div className={styles.grid}>
        <div className={styles.wide}>
          <Field
            label={t("form.title")}
            required
            maxLength={120}
            placeholder={t("form.titlePlaceholder")}
            dir="auto"
            value={values.title}
            error={messageFor("title")}
            onChange={(event) => {
              set("title", event.target.value);
            }}
          />
        </div>
        <Field
          as="select"
          label={t("form.option")}
          value={values.option}
          error={messageFor("option")}
          onChange={(event) => {
            set("option", event.target.value);
          }}
        >
          <option value="">{t("form.optionNone")}</option>
          {topics.map((topic) => (
            <TopicChoices key={topic.slug} topic={topic} />
          ))}
        </Field>
        <Field
          type="date"
          label={t("form.date")}
          required
          value={values.date}
          error={messageFor("date")}
          onChange={(event) => {
            set("date", event.target.value);
          }}
        />
        <Field
          type="time"
          label={t("form.time")}
          required
          value={values.time}
          error={messageFor("time")}
          onChange={(event) => {
            set("time", event.target.value);
          }}
        />
        <Field
          as="select"
          label={t("form.duration")}
          value={values.duration}
          error={messageFor("duration")}
          onChange={(event) => {
            set("duration", event.target.value);
          }}
        >
          {durations.map((minutes) => (
            <option key={minutes} value={minutes}>
              {t("form.durationOption", { minutes })}
            </option>
          ))}
        </Field>
        <fieldset className={styles.platform}>
          <legend className={styles.legend}>{t("form.platform")}</legend>
          <div className={styles.radios}>
            {PLATFORMS.map((platform) => (
              <label key={platform} className={styles.radio}>
                <input
                  type="radio"
                  name="platform"
                  value={platform}
                  checked={values.platform === platform}
                  onChange={() => {
                    set("platform", platform);
                  }}
                />
                {t(`platform.${platform}`)}
              </label>
            ))}
          </div>
        </fieldset>
        <Field
          type="url"
          label={t("form.joinUrl")}
          required
          dir="ltr"
          maxLength={2048}
          placeholder="https://"
          hint={t("form.joinUrlHint")}
          value={values.joinUrl}
          error={messageFor("joinUrl")}
          onChange={(event) => {
            set("joinUrl", event.target.value);
          }}
        />
      </div>
      {errors?.general ? (
        <Alert tone="error" title={t(errors.general)} />
      ) : null}
      <div className={styles.actions}>
        <Button
          type="submit"
          size="md"
          disabled={pending}
          aria-disabled={pending}
        >
          {pending ? pendingLabel : submitLabel}
        </Button>
        {extra}
      </div>
    </form>
  );
}
