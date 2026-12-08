/** Settings of one path (A03): status, field, cover, audience, hours and the review date; sends only what changed. The owner has its own dialog. */
import { useEffect, useRef, useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { useToday } from "../../clock";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { CoverInput } from "./CoverInput";
import { FieldSelect } from "../admin-fields/FieldSelect";
import type { SettingsFocus } from "./pathRow";
import styles from "./PathSettingsDialog.module.css";
import { changesOf, HOURS_MAX, missingForLive, problemsOf, takesDown, valuesOf, type SettingsField, type SettingsProblems, type SettingsValues } from "./settingsForm";
import type { AdminPath } from "./useAdminPaths";
import { useUpdatePath } from "./useUpdatePath";

const STATUSES = ["draft", "coming_soon", "live"] as const;
const LEVELS = ["beginner", "intermediate", "advanced"] as const;

/** The server's reasons that sit beside one field, by error code. */
const FIELD_OF_CODE: Record<string, SettingsField> = {
  invalid_hours: "hours",
  invalid_review_date: "reviewedOn",
};
const PROBLEM_OF_CODE: Record<string, string> = {
  invalid_hours: "hours",
  invalid_review_date: "reviewFuture",
};
const INCOMPLETE_FIELDS: Record<string, "owner" | "audience" | "hours"> = { owner: "owner", audience: "audience", hours: "hours" };
const FOCUS_TARGET: Record<SettingsFocus, string> = { status: "#path-status", review: "#path-reviewed-on", audience: "#path-audience", hours: "#path-essentials" };

interface Props {
  path: AdminPath;
  focus: SettingsFocus;
  open: boolean;
  onClose: () => void;
}

/** The dialog; its form is mounted only while open, so each opening starts from the row. */
export function PathSettingsDialog({ path, focus, open, onClose }: Props) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  return (
    <Modal open={open} onClose={onClose} title={t("settings.title", { title: path.title[lang] })}>
      <SettingsForm path={path} focus={focus} onClose={onClose} />
    </Modal>
  );
}

/** The field the opener points at gets focus after the dialog has taken it. */
function useFocusOnOpen(focus: SettingsFocus) {
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      form.current?.querySelector<HTMLElement>(FOCUS_TARGET[focus])?.focus();
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, [focus]);
  return form;
}

function SettingsForm({ path, focus, onClose }: Omit<Props, "open">) {
  const { t } = useTranslation("admin-paths");
  const { t: tf } = useTranslation("admin-fields");
  const { lang } = useLanguage();
  const today = useToday();
  const toast = useToast();
  const formRef = useFocusOnOpen(focus);
  const save = useUpdatePath(path.slug);
  const [values, setValues] = useState<SettingsValues>(() => valuesOf(path, focus, today));
  const [confirmed, setConfirmed] = useState(false);
  const [shown, setShown] = useState<SettingsProblems | null>(null);

  const set = <K extends keyof SettingsValues>(key: K, value: SettingsValues[K]) => {
    setValues((current) => ({ ...current, [key]: value }));
  };
  const changes = changesOf(path, values);
  const down = takesDown(path, values);
  const failure = save.error instanceof ApiError ? save.error : null;
  const serverField = failure ? FIELD_OF_CODE[failure.code] : undefined;
  const serverFieldChoice = failure?.fields.field !== undefined;
  const serverCover = failure?.fields.cover_url !== undefined;
  const missing = failure?.code === "path_incomplete" ? Object.keys(failure.fields).flatMap((name) => INCOMPLETE_FIELDS[name] ?? []) : [];
  const lacking = values.status === "live" && path.status !== "live" ? missingForLive(path, values) : [];
  const shownMissing = missing.length > 0 ? missing : lacking;

  const problemText = (field: SettingsField): string | undefined => {
    const own = shown?.[field];
    if (field === "cover" && (own || serverCover)) return t("cover.invalid");
    if (own) return t(`settings.problem.${own}`);
    if ((missing as string[]).includes(field)) return t(`settings.incomplete.${field}`);
    if (serverField === field && failure) return t(`settings.problem.${PROBLEM_OF_CODE[failure.code] ?? "hours"}`);
    return undefined;
  };

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (save.isPending || Object.keys(changes).length === 0) return;
    const found = problemsOf(path, values, today);
    setShown(found);
    if (Object.keys(found).length > 0) return;
    if (down && !confirmed) return;
    save.mutate(changes, {
      onSuccess: () => {
        onClose();
        toast.show({ message: t("settings.saved", { title: path.title[lang] }) });
      },
    });
  };

  const ownReason = failure?.code === "path_not_found";
  const generic = save.isError && !serverField && !serverFieldChoice && !serverCover && failure?.code !== "path_incomplete";
  const alertText = ownReason && failure ? t(`settings.error.${failure.code}`) : generic ? t(errorKey(save.error)) : null;
  const fieldProblem = shown?.field ? "missing" : serverFieldChoice ? "invalid" : undefined;
  const fieldText = fieldProblem ? tf(`select.problem.${fieldProblem}`) : undefined;

  return (
    <form ref={formRef} noValidate onSubmit={submit} className={styles.form}>
      <FieldSelect id="path-field" value={values.field} current={path.field} error={fieldText} onChange={(slug) => { set("field", slug); }} />
      <CoverInput value={values.cover} error={problemText("cover")} onChange={(link) => { set("cover", link); }} />
      <Field as="select" id="path-status" label={t("settings.status")} value={values.status} onChange={(event) => { set("status", event.target.value as SettingsValues["status"]); setConfirmed(false); }}>
        {STATUSES.map((status) => (
          <option key={status} value={status}>{t(`status.${status}`)}</option>
        ))}
      </Field>
      {down ? (
        <label className={styles.confirm}>
          <input type="checkbox" checked={confirmed} onChange={(event) => { setConfirmed(event.target.checked); }} />
          <span>{t("settings.confirmDown", { title: path.title[lang] })}</span>
        </label>
      ) : null}
      {down && !confirmed && shown ? <p role="alert" className={styles.error}>{t("settings.confirmRequired")}</p> : null}
      <Field as="select" id="path-audience" label={t("settings.audience")} value={values.audience} error={problemText("audience")} onChange={(event) => { set("audience", event.target.value); }}>
        {path.audience === null ? <option value="">{t("settings.audienceNone")}</option> : null}
        {LEVELS.map((level) => (
          <option key={level} value={level}>{t(`audience.${level}`)}</option>
        ))}
      </Field>
      <fieldset className={styles.hours} aria-describedby={problemText("hours") ? "path-hours-error" : undefined}>
        <legend className={styles.legend}>{t("settings.hours")}</legend>
        <div className={styles.hoursRow}>
          {(["essentials", "practitioner", "mastery"] as const).map((depth) => (
            <Field key={depth} id={`path-${depth}`} label={t(`depth.${depth}`)} type="number" inputMode="numeric" min={1} max={HOURS_MAX} value={values[depth]} onChange={(event) => { set(depth, event.target.value); }} />
          ))}
        </div>
        {problemText("hours") ? <p id="path-hours-error" className={styles.error}>{problemText("hours")}</p> : null}
      </fieldset>
      <Field id="path-reviewed-on" type="date" label={t("settings.reviewedOn")} value={values.reviewedOn} max={today} error={problemText("reviewedOn")} onChange={(event) => { set("reviewedOn", event.target.value); }} />
      {shownMissing.length > 0 ? <Alert tone={missing.length > 0 ? "error" : "warning"} title={t("settings.notReady", { fields: shownMissing.map((field) => t(`settings.fieldName.${field}`)).join(t("settings.listSeparator")) })} /> : null}
      {alertText ? <Alert tone="error" title={alertText} /> : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" disabled={Object.keys(changes).length === 0} aria-busy={save.isPending}>
          {save.isPending ? t("settings.saving") : t("settings.save")}
        </Button>
        <Button type="button" size="md" variant="secondary" onClick={onClose}>
          {t("settings.cancel")}
        </Button>
      </div>
    </form>
  );
}
