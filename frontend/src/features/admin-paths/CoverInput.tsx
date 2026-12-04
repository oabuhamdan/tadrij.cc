/** The cover image link field of the create and settings dialogs: a text input with a hint, the inline error and a clear button (spec feature 2 "covers"). */
import { useTranslation } from "react-i18next";
import { Button, Field } from "../../design-system";
import styles from "./PathSettingsDialog.module.css";

interface Props {
  value: string;
  /** Already-translated error text. */
  error: string | undefined;
  onChange: (link: string) => void;
}

/** A link is typed, never uploaded (README.md "Media"); the link is always left to right. */
export function CoverInput({ value, error, onChange }: Props) {
  const { t } = useTranslation("admin-paths");
  return (
    <div className={styles.cover}>
      <Field
        type="url"
        inputMode="url"
        dir="ltr"
        autoComplete="off"
        maxLength={2048}
        label={t("cover.label")}
        hint={t("cover.hint")}
        value={value}
        error={error}
        onChange={(event) => { onChange(event.target.value); }}
      />
      {value === "" ? null : (
        <Button type="button" size="sm" variant="secondary" onClick={() => { onChange(""); }}>
          {t("cover.clear")}
        </Button>
      )}
    </div>
  );
}
