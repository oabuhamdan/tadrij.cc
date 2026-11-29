/** "Other links" of a resource: up to 5 labelled https links (label in both languages, url). Errors are shown per row once the owner touched it or tried to save. */
import { useTranslation } from "react-i18next";
import { Button, Field } from "../../design-system";
import styles from "./ResourceLinksEditor.module.css";
import { MAX_LENGTH, MAX_LINKS, type LinkDraft } from "./resourceRules";

interface ResourceLinksEditorProps {
  idPrefix: string;
  links: readonly LinkDraft[];
  /** Translated error per field key (`links.0.url`, `links.1.label.ar`), already limited to what is shown. */
  errorOf: (key: string) => string | undefined;
  onChange: (links: LinkDraft[]) => void;
  onTouch: (key: string) => void;
}

export function ResourceLinksEditor({ idPrefix, links, errorOf, onChange, onTouch }: ResourceLinksEditorProps) {
  const { t } = useTranslation("path-editor");
  const replace = (index: number, link: LinkDraft) => {
    onChange(links.map((item, at) => (at === index ? link : item)));
  };
  return (
    <fieldset className={styles.block}>
      <legend className={styles.legend}>{t("resource.links.title")}</legend>
      {links.length === 0 ? <p className={styles.empty}>{t("resource.links.empty")}</p> : null}
      <ul className={styles.list}>
        {links.map((link, index) => (
          <li key={index} className={styles.row}>
            <div className={styles.fields} role="group" aria-label={t("resource.links.rowLabel", { n: index + 1 })}>
              <Field
                id={`${idPrefix}-link-${index}-ar`}
                label={t("resource.links.labelAr")}
                value={link.label.ar}
                dir="rtl"
                maxLength={MAX_LENGTH.label + 100}
                autoComplete="off"
                error={errorOf(`links.${index}.label.ar`)}
                onChange={(event) => { replace(index, { ...link, label: { ...link.label, ar: event.target.value } }); }}
                onBlur={() => { onTouch(`links.${index}.label.ar`); }}
              />
              <Field
                id={`${idPrefix}-link-${index}-en`}
                label={t("resource.links.labelEn")}
                value={link.label.en}
                dir="ltr"
                maxLength={MAX_LENGTH.label + 100}
                autoComplete="off"
                error={errorOf(`links.${index}.label.en`)}
                onChange={(event) => { replace(index, { ...link, label: { ...link.label, en: event.target.value } }); }}
                onBlur={() => { onTouch(`links.${index}.label.en`); }}
              />
              <Field
                id={`${idPrefix}-link-${index}-url`}
                label={t("resource.links.url")}
                value={link.url}
                dir="ltr"
                inputMode="url"
                placeholder="https://"
                autoComplete="off"
                error={errorOf(`links.${index}.url`)}
                onChange={(event) => { replace(index, { ...link, url: event.target.value }); }}
                onBlur={() => { onTouch(`links.${index}.url`); }}
              />
            </div>
            <button
              type="button"
              className={styles.remove}
              aria-label={t("resource.links.remove", { n: index + 1 })}
              onClick={() => { onChange(links.filter((_, at) => at !== index)); }}
            >
              {"×"}
            </button>
          </li>
        ))}
      </ul>
      {links.length >= MAX_LINKS ? <p className={styles.note}>{t("resource.links.full", { max: MAX_LINKS })}</p> : null}
      <Button
        variant="secondary"
        size="sm"
        disabled={links.length >= MAX_LINKS}
        onClick={() => { onChange([...links, { label: { ar: "", en: "" }, url: "" }]); }}
      >
        {t("resource.links.add")}
      </Button>
    </fieldset>
  );
}
