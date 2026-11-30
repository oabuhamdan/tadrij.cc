/** "Manage fields" on A03: the admin's list of fields with add, rename, reorder and delete (roadmap item 22, feature `fields`). */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Alert, EmptyState, ErrorState, LoadingState, Modal, useToast } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { moved } from "./fieldForm";
import { FieldItem } from "./FieldItem";
import styles from "./ManageFieldsDialog.module.css";
import { NameForm } from "./NameForm";
import { useAdminFields } from "./useAdminFields";
import { useAddField, useReorderFields } from "./useFieldMutations";

interface Props {
  open: boolean;
  onClose: () => void;
}

/** The dialog; its body is mounted only while open, so the list loads when the admin asks for it. */
export function ManageFieldsDialog({ open, onClose }: Props) {
  const { t } = useTranslation("admin-fields");
  return (
    <Modal open={open} onClose={onClose} title={t("title")}>
      <FieldsBody />
    </Modal>
  );
}

function FieldsBody() {
  const { t } = useTranslation("admin-fields");
  const { lang } = useLanguage();
  const toast = useToast();
  const query = useAdminFields(true);
  const add = useAddField();
  const reorder = useReorderFields();
  const [formKey, setFormKey] = useState(0);
  const rows = query.data ?? [];

  return (
    <div className={styles.body}>
      <p className={styles.lead}>{t("lead")}</p>
      {query.isPending ? <LoadingState label={t("list.loading")} /> : null}
      {query.isError && !query.data ? (
        <ErrorState title={t("list.error.title")} body={t("list.error.body")} onRetry={() => void query.refetch()} />
      ) : null}
      {query.data && rows.length === 0 ? <EmptyState title={t("list.empty.title")} body={t("list.empty.body")} headingLevel={3} /> : null}
      {reorder.isError ? <Alert tone="error" title={t("error.reorder")} /> : null}
      {rows.length > 0 ? (
        <ul className={styles.list} aria-label={t("list.label")}>
          {rows.map((field, index) => (
            <FieldItem
              key={field.slug}
              field={field}
              first={index === 0}
              last={index === rows.length - 1}
              busy={reorder.isPending}
              onMove={(step) => { reorder.mutate(moved(rows, index, step)); }}
            />
          ))}
        </ul>
      ) : null}
      <h3 className={styles.heading}>{t("form.newHeading")}</h3>
      <NameForm
        key={formKey}
        idPrefix="new-field"
        initial={{ ar: "", en: "" }}
        submitLabel={t("form.add")}
        pendingLabel={t("form.adding")}
        pending={add.isPending}
        failure={add.error}
        onSubmit={(name) => {
          add.mutate(name, {
            onSuccess: (row) => {
              setFormKey((key) => key + 1);
              toast.show({ message: t("form.added", { name: row.name[lang] }) });
            },
          });
        }}
      />
    </div>
  );
}
