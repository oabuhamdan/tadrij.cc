/** "+ New path" (A03): title and summary in both languages and a cover; the new draft is announced and focused by the page. */
import { useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { COVER_KINDS, createBody, createProblems, EMPTY_CREATE, SUMMARY_MAX, TITLE_MAX, type CreateField, type CreateProblems, type CreateValues } from "./createForm";
import styles from "./PathSettingsDialog.module.css";
import { FieldSelect } from "../admin-fields/FieldSelect";
import { useCreatePath } from "./useCreatePath";

interface Props {
  open: boolean;
  onClose: () => void;
  /** Called with the new path's slug once it exists. */
  onCreated: (slug: string) => void;
}

/** The dialog; the form is mounted only while open, so it starts empty each time. */
export function CreatePathDialog({ open, onClose, onCreated }: Props) {
  const { t } = useTranslation("admin-paths");
  return (
    <Modal open={open} onClose={onClose} title={t("create.title")}>
      <CreateForm onClose={onClose} onCreated={onCreated} />
    </Modal>
  );
}

const SERVER_FIELDS: Record<string, CreateField> = {
  "title.ar": "titleAr",
  "title.en": "titleEn",
  "summary.ar": "summaryAr",
  "summary.en": "summaryEn",
  field: "field",
};

function CreateForm({ onClose, onCreated }: Omit<Props, "open">) {
  const { t } = useTranslation("admin-paths");
  const { t: tf } = useTranslation("admin-fields");
  const toast = useToast();
  const create = useCreatePath();
  const [values, setValues] = useState<CreateValues>(EMPTY_CREATE);
  const [problems, setProblems] = useState<CreateProblems>({});

  const set = <K extends keyof CreateValues>(key: K, value: CreateValues[K]) => {
    setValues((current) => ({ ...current, [key]: value }));
  };

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (create.isPending) return;
    const found = createProblems(values);
    setProblems(found);
    if (Object.keys(found).length > 0) return;
    create.mutate(createBody(values), {
      onSuccess: (row) => {
        onClose();
        onCreated(row.slug);
        toast.show({ message: t("create.created") });
      },
    });
  };

  const serverProblems: CreateProblems = {};
  if (create.error instanceof ApiError) {
    for (const name of Object.keys(create.error.fields)) {
      const field = SERVER_FIELDS[name];
      if (field) serverProblems[field] = "invalid";
    }
  }
  const shown: CreateProblems = { ...serverProblems, ...problems };
  const text = (field: CreateField, max: number): string | undefined => {
    const problem = shown[field];
    return problem ? t(`create.problem.${problem}`, { max }) : undefined;
  };
  const fieldProblem = shown.field;
  const fieldText = fieldProblem ? tf(`select.problem.${fieldProblem === "missing" ? "missing" : "invalid"}`) : undefined;
  const generic = create.isError && Object.keys(serverProblems).length === 0 ? t(errorKey(create.error)) : null;

  const field = (key: CreateField, label: string, max: number, dir: "rtl" | "ltr", multiline: boolean) => {
    const common = { label, dir, lang: dir === "rtl" ? "ar" : "en", maxLength: max * 2, value: values[key], error: text(key, max) };
    const onChange = (event: { target: { value: string } }) => {
      set(key, event.target.value);
    };
    return multiline ? (
      <Field as="textarea" rows={3} aria-required="true" {...common} onChange={onChange} />
    ) : (
      <Field aria-required="true" {...common} onChange={onChange} />
    );
  };

  return (
    <form noValidate onSubmit={submit} className={styles.form}>
      {field("titleAr", t("create.titleAr"), TITLE_MAX, "rtl", false)}
      {field("titleEn", t("create.titleEn"), TITLE_MAX, "ltr", false)}
      {field("summaryAr", t("create.summaryAr"), SUMMARY_MAX, "rtl", true)}
      {field("summaryEn", t("create.summaryEn"), SUMMARY_MAX, "ltr", true)}
      <FieldSelect id="create-field" value={values.field} error={fieldText} onChange={(slug) => { set("field", slug); }} />
      <Field as="select" label={t("create.cover")} value={values.cover} onChange={(event) => { set("cover", event.target.value as CreateValues["cover"]); }}>
        {COVER_KINDS.map((kind) => (
          <option key={kind} value={kind}>{t(`cover.${kind}`)}</option>
        ))}
      </Field>
      {generic ? <Alert tone="error" title={generic} /> : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" aria-busy={create.isPending}>
          {create.isPending ? t("create.saving") : t("create.save")}
        </Button>
        <Button type="button" size="md" variant="secondary" onClick={onClose}>
          {t("settings.cancel")}
        </Button>
      </div>
    </form>
  );
}
