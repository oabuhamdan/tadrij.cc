/** The required Field select of the create and settings dialogs: options from the admin fields, labels in the current language. */
import { useTranslation } from "react-i18next";
import { Alert, Button, Field } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import { useAdminFields, type AdminField } from "./useAdminFields";

interface Props {
  id: string;
  value: string;
  onChange: (slug: string) => void;
  /** Error text already translated (the dialog knows its own problems). */
  error?: string | undefined;
  /** The path's current field, kept selectable while the list loads or if it fails. */
  current?: { slug: string; name: { ar: string; en: string } } | null;
}

/** A select over `GET /api/admin/fields`; a failed load shows an alert with retry. */
export function FieldSelect({ id, value, onChange, error, current = null }: Props) {
  const { t } = useTranslation("admin-fields");
  const { lang } = useLanguage();
  const query = useAdminFields(true);
  const options: Pick<AdminField, "slug" | "name">[] = query.data ?? [];
  const listed = current && !options.some((option) => option.slug === current.slug) ? [current, ...options] : options;
  return (
    <>
      {query.isError ? (
        <Alert tone="error" title={t("select.failed")} action={<Button size="sm" variant="secondary" onClick={() => void query.refetch()}>{t("select.retry")}</Button>} />
      ) : null}
      <Field as="select" id={id} label={t("select.label")} aria-required="true" value={value} error={error} onChange={(event) => { onChange(event.target.value); }}>
        <option value="">{t("select.placeholder")}</option>
        {listed.map((option) => (
          <option key={option.slug} value={option.slug}>{option.name[lang]}</option>
        ))}
      </Field>
    </>
  );
}
