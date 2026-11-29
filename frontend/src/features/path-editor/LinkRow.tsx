/** One editable link: kind with its colour swatch, label in Arabic and English, url, and move up, move down, remove. */
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Field } from "../../design-system";
import { kindClass, MONOGRAM } from "./linkKinds";
import {
  LINK_KINDS,
  type LinkDraft,
  type LinkErrorCode,
  type LinkErrors,
  type LinkKind,
} from "./linkRules";
import styles from "./LinkRow.module.css";

export type LinkField = "labelAr" | "labelEn" | "url";

interface LinkRowProps {
  /** The row's stable id, part of its first field's DOM id. */
  id: number;
  /** 1-based position, used in the accessible names. */
  position: number;
  total: number;
  link: LinkDraft;
  /** Errors to show now (already limited to the fields the owner has touched, plus the server's). */
  errors: LinkErrors;
  /** True for a freshly added row: its first field takes focus. */
  focusFirst: boolean;
  onChange: (link: LinkDraft, field: LinkField | "kind") => void;
  onBlur: (field: LinkField) => void;
  onMove: (delta: -1 | 1) => void;
  onRemove: () => void;
}

export function LinkRow({
  id,
  position,
  total,
  link,
  errors,
  focusFirst,
  onChange,
  onBlur,
  onMove,
  onRemove,
}: LinkRowProps) {
  const { t } = useTranslation("path-editor");
  const message = (code: LinkErrorCode | undefined) =>
    code ? t(`links.errors.${code}`) : undefined;
  const named = { n: position };
  const firstFieldId = `link-${id}-label-ar`;
  useEffect(() => {
    if (focusFirst) document.getElementById(firstFieldId)?.focus();
  }, [focusFirst, firstFieldId]);
  return (
    <li>
      <div
        role="group"
        className={styles.row}
        aria-label={t("links.rowLabel", named)}
      >
        <span
          className={`${styles.swatch} ${kindClass(link.kind)}`}
          aria-hidden="true"
        >
          {MONOGRAM[link.kind]}
        </span>
        <div className={styles.fields}>
          <Field
            as="select"
            label={t("links.kind")}
            value={link.kind}
            onChange={(event) => {
              onChange(
                { ...link, kind: event.target.value as LinkKind },
                "kind",
              );
            }}
            onBlur={() => {
              onBlur("url");
            }}
          >
            {LINK_KINDS.map((kind) => (
              <option key={kind} value={kind}>
                {t(`links.kinds.${kind}`)}
              </option>
            ))}
          </Field>
          <Field
            label={t("links.labelAr")}
            value={link.label.ar}
            maxLength={200}
            id={firstFieldId}
            dir="rtl"
            error={message(errors.labelAr)}
            onChange={(event) => {
              onChange(
                { ...link, label: { ...link.label, ar: event.target.value } },
                "labelAr",
              );
            }}
            onBlur={() => {
              onBlur("labelAr");
            }}
          />
          <Field
            label={t("links.labelEn")}
            value={link.label.en}
            maxLength={200}
            dir="ltr"
            error={message(errors.labelEn)}
            onChange={(event) => {
              onChange(
                { ...link, label: { ...link.label, en: event.target.value } },
                "labelEn",
              );
            }}
            onBlur={() => {
              onBlur("labelEn");
            }}
          />
          <Field
            label={t("links.url")}
            value={link.url}
            type="url"
            inputMode="url"
            dir="ltr"
            autoComplete="off"
            spellCheck={false}
            error={message(errors.url)}
            onChange={(event) => {
              onChange({ ...link, url: event.target.value }, "url");
            }}
            onBlur={() => {
              onBlur("url");
            }}
          />
        </div>
        <div className={styles.actions}>
          <button
            type="button"
            className={styles.action}
            disabled={position === 1}
            aria-label={t("links.moveUp", named)}
            title={t("links.moveUp", named)}
            onClick={() => {
              onMove(-1);
            }}
          >
            {"↑"}
          </button>
          <button
            type="button"
            className={styles.action}
            disabled={position === total}
            aria-label={t("links.moveDown", named)}
            title={t("links.moveDown", named)}
            onClick={() => {
              onMove(1);
            }}
          >
            {"↓"}
          </button>
          <button
            type="button"
            className={`${styles.action} ${styles.remove}`}
            aria-label={t("links.remove", named)}
            title={t("links.remove", named)}
            onClick={onRemove}
          >
            {"×"}
          </button>
        </div>
      </div>
    </li>
  );
}
