/** One field in the manage dialog: names, counts, up and down, rename and a two-step delete that explains `field_in_use`. */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./ManageFieldsDialog.module.css";
import { NameForm } from "./NameForm";
import type { AdminField } from "./useAdminFields";
import { useDeleteField, useRenameField } from "./useFieldMutations";

interface Props {
  field: AdminField;
  /** Position in the list, to disable up at the top and down at the bottom. */
  first: boolean;
  last: boolean;
  busy: boolean;
  onMove: (step: -1 | 1) => void;
}

/** The delete failure as a sentence: the counts when the field is in use, else the generic reason. */
function deleteMessage(error: ApiError, t: TFunction<"admin-fields">): string {
  if (error.code === "field_in_use" || error.code === "field_not_found") {
    return t(`error.${error.code}`, { paths: error.fields.paths ?? "0", trainers: error.fields.trainers ?? "0" });
  }
  return t(errorKey(error));
}

/** A field row; rename swaps it for a form, delete asks once more. */
export function FieldItem({ field, first, last, busy, onMove }: Props) {
  const { t } = useTranslation("admin-fields");
  const { lang } = useLanguage();
  const toast = useToast();
  const [mode, setMode] = useState<"view" | "rename" | "confirm">("view");
  const rename = useRenameField();
  const remove = useDeleteField();
  const name = field.name[lang];
  const other = field.name[lang === "ar" ? "en" : "ar"];
  const failure = remove.error instanceof ApiError ? remove.error : null;

  if (mode === "rename") {
    return (
      <li className={styles.row}>
        <NameForm
          idPrefix={`field-${field.slug}`}
          initial={{ ar: field.name.ar, en: field.name.en }}
          submitLabel={t("row.save")}
          pendingLabel={t("row.saving")}
          pending={rename.isPending}
          failure={rename.error}
          onCancel={() => { setMode("view"); }}
          onSubmit={(next) => {
            rename.mutate({ slug: field.slug, name: next }, {
              onSuccess: (row) => {
                setMode("view");
                toast.show({ message: t("form.renamed", { name: row.name[lang] }) });
              },
            });
          }}
        />
      </li>
    );
  }

  return (
    <li className={styles.row}>
      <div className={styles.names}>
        <strong dir="auto" className={styles.name}>{name}</strong>
        <span dir="auto" className={styles.other}>{other}</span>
      </div>
      <p className={styles.counts}>
        {t("row.counts", { paths: field.path_count, drafts: field.draft_path_count, trainers: field.trainer_count })}
      </p>
      {failure ? <Alert tone="error" title={deleteMessage(failure, t)} /> : null}
      <div className={styles.actions}>
        <Button size="sm" variant="secondary" disabled={first || busy} aria-label={t("row.moveUp", { name })} onClick={() => { onMove(-1); }}>
          {"↑"}
        </Button>
        <Button size="sm" variant="secondary" disabled={last || busy} aria-label={t("row.moveDown", { name })} onClick={() => { onMove(1); }}>
          {"↓"}
        </Button>
        <Button size="sm" variant="secondary" aria-label={t("row.renameNamed", { name })} onClick={() => { setMode("rename"); }}>
          {t("row.rename")}
        </Button>
        {mode === "confirm" ? (
          <>
            <Button
              size="sm"
              aria-busy={remove.isPending}
              aria-label={t("row.confirmDeleteNamed", { name })}
              onClick={() => {
                remove.mutate(field.slug, {
                  onSuccess: () => { toast.show({ message: t("form.deleted", { name }) }); },
                  onError: () => { setMode("view"); },
                });
              }}
            >
              {t("row.confirmDelete")}
            </Button>
            <Button size="sm" variant="secondary" onClick={() => { setMode("view"); }}>
              {t("row.cancel")}
            </Button>
          </>
        ) : (
          <Button size="sm" variant="secondary" aria-label={t("row.deleteNamed", { name })} onClick={() => { remove.reset(); setMode("confirm"); }}>
            {t("row.delete")}
          </Button>
        )}
      </div>
    </li>
  );
}
