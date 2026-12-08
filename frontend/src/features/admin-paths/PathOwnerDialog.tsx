/** Owner and backup owner of one path (A03); sends only what changed. Everything else lives in the settings dialog. */
import { useEffect, useRef, useState, type SubmitEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, Field, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { ownerChangesOf, ownerProblemsOf, ownerValuesOf, type OwnerField, type OwnerValues } from "./ownerForm";
import styles from "./PathSettingsDialog.module.css";
import type { AdminPath, PathOwner } from "./useAdminPaths";
import { useOwnerOptions } from "./useOwnerOptions";
import { useUpdatePath } from "./useUpdatePath";

/** The server's reasons that sit beside one field, by error code: the field and its `owner.problem.*` key. */
const BESIDE_FIELD: Record<string, { field: OwnerField; problem: string }> = {
  backup_same_as_owner: { field: "backup", problem: "backupSameAsOwner" },
  backup_without_owner: { field: "backup", problem: "backupWithoutOwner" },
  trainer_not_found: { field: "owner", problem: "trainerNotFound" },
};

interface Props {
  path: AdminPath;
  open: boolean;
  onClose: () => void;
}

/** The dialog; its form is mounted only while open, so each opening starts from the row. */
export function PathOwnerDialog({ path, open, onClose }: Props) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  return (
    <Modal open={open} onClose={onClose} title={t("owner.title", { title: path.title[lang] })}>
      <OwnerForm path={path} onClose={onClose} />
    </Modal>
  );
}

function ownerLabel(option: PathOwner, lang: "ar" | "en", noSignIn: string): string {
  return option.has_account ? option.name[lang] : `${option.name[lang]} (${noSignIn})`;
}

/** The owner select gets focus after the dialog has taken it. */
function useFocusOwner() {
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      form.current?.querySelector<HTMLElement>("#path-owner")?.focus();
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, []);
  return form;
}

function OwnerForm({ path, onClose }: Omit<Props, "open">) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  const toast = useToast();
  const formRef = useFocusOwner();
  const options = useOwnerOptions(true);
  const save = useUpdatePath(path.slug);
  const [values, setValues] = useState<OwnerValues>(() => ownerValuesOf(path));
  const [shown, setShown] = useState<ReturnType<typeof ownerProblemsOf> | null>(null);

  const changes = ownerChangesOf(path, values);
  const failure = save.error instanceof ApiError ? save.error : null;
  const beside = failure ? BESIDE_FIELD[failure.code] : undefined;
  const choices = options.data ?? [];
  const noSignIn = t("owner.noSignIn");

  const problemText = (field: OwnerField): string | undefined => {
    const own = shown?.[field];
    if (own) return t(`owner.problem.${own}`);
    if (beside?.field === field) return t(`owner.problem.${beside.problem}`);
    return undefined;
  };

  const submit = (event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (save.isPending || Object.keys(changes).length === 0) return;
    const found = ownerProblemsOf(values);
    setShown(found);
    if (Object.keys(found).length > 0) return;
    save.mutate(changes, {
      onSuccess: () => {
        onClose();
        toast.show({ message: t("settings.saved", { title: path.title[lang] }) });
      },
    });
  };

  const alertText = failure?.code === "path_not_found" ? t("settings.error.path_not_found") : save.isError && !beside ? t(errorKey(save.error)) : null;

  return (
    <form ref={formRef} noValidate onSubmit={submit} className={styles.form}>
      {options.isError ? (
        <Alert tone="error" title={t("settings.optionsFailed")} action={<Button size="sm" variant="secondary" onClick={() => void options.refetch()}>{t("retry")}</Button>} />
      ) : null}
      <OwnerSelect id="path-owner" label={t("settings.owner")} value={values.owner} options={choices} current={path.owner} lang={lang} noSignIn={noSignIn} none={t("settings.noOwner")} error={problemText("owner")} onChange={(slug) => { setValues((current) => ({ ...current, owner: slug })); }} />
      <OwnerSelect id="path-backup" label={t("settings.backup")} value={values.backup} options={choices} current={path.backup_owner} lang={lang} noSignIn={noSignIn} none={t("settings.noOwner")} error={problemText("backup")} onChange={(slug) => { setValues((current) => ({ ...current, backup: slug })); }} />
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

interface OwnerSelectProps {
  id: string;
  label: string;
  value: string;
  options: PathOwner[];
  current: PathOwner | null;
  lang: "ar" | "en";
  noSignIn: string;
  none: string;
  error: string | undefined;
  onChange: (slug: string) => void;
}

/** A trainer select; the row's current trainer stays selectable while the options load or if they fail. */
function OwnerSelect({ id, label, value, options, current, lang, noSignIn, none, error, onChange }: OwnerSelectProps) {
  const listed = current && !options.some((option) => option.slug === current.slug) ? [current, ...options] : options;
  return (
    <Field as="select" id={id} label={label} value={value} error={error} onChange={(event) => { onChange(event.target.value); }}>
      <option value="">{none}</option>
      {listed.map((option) => (
        <option key={option.slug} value={option.slug}>{ownerLabel(option, lang, noSignIn)}</option>
      ))}
    </Field>
  );
}
