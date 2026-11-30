/** Two name inputs (Arabic, English) with the server's limits; used to add a field and to rename one. */
import { useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, Field } from "../../design-system";
import { nameBody, nameProblems, NAME_MAX, serverNameProblems, type NameProblems, type NameValues } from "./fieldForm";
import styles from "./ManageFieldsDialog.module.css";
import type { FieldName } from "./useAdminFields";

interface Props {
  initial: NameValues;
  /** Used in ids and labels so two forms on one page stay distinct. */
  idPrefix: string;
  submitLabel: string;
  pendingLabel: string;
  pending: boolean;
  failure: unknown;
  onSubmit: (name: FieldName) => void;
  onCancel?: () => void;
}

/** The form; it checks the names as the server does, then hands the cleaned names to `onSubmit`. */
export function NameForm({ initial, idPrefix, submitLabel, pendingLabel, pending, failure, onSubmit, onCancel }: Props) {
  const { t } = useTranslation("admin-fields");
  const [values, setValues] = useState<NameValues>(initial);
  const [problems, setProblems] = useState<NameProblems>({});

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending) return;
    const found = nameProblems(values);
    setProblems(found);
    if (Object.keys(found).length > 0) return;
    onSubmit(nameBody(values));
  };

  const server = failure instanceof ApiError ? serverNameProblems(failure.fields) : {};
  const shown: NameProblems = { ...server, ...problems };
  const text = (key: keyof NameValues): string | undefined => {
    const problem = shown[key];
    return problem ? t(`form.problem.${problem}`, { max: NAME_MAX }) : undefined;
  };
  const generic = failure instanceof ApiError && Object.keys(server).length === 0 ? failure : null;

  return (
    <form noValidate onSubmit={submit} className={styles.form}>
      <Field id={`${idPrefix}-ar`} label={t("form.nameAr")} dir="rtl" lang="ar" maxLength={NAME_MAX * 2} aria-required="true" value={values.ar} error={text("ar")} onChange={(event) => { setValues({ ...values, ar: event.target.value }); }} />
      <Field id={`${idPrefix}-en`} label={t("form.nameEn")} dir="ltr" lang="en" maxLength={NAME_MAX * 2} aria-required="true" value={values.en} error={text("en")} onChange={(event) => { setValues({ ...values, en: event.target.value }); }} />
      {generic ? <Alert tone="error" title={generic.code === "field_not_found" ? t("error.field_not_found") : t(errorKey(generic))} /> : null}
      <div className={styles.actions}>
        <Button type="submit" size="md" aria-busy={pending}>
          {pending ? pendingLabel : submitLabel}
        </Button>
        {onCancel ? (
          <Button type="button" size="md" variant="secondary" onClick={onCancel}>
            {t("row.cancel")}
          </Button>
        ) : null}
      </div>
    </form>
  );
}
