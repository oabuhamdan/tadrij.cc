/**
 * A labelled form field (`Main.dc.html`, "Input field"): label, control, hint and error, tied
 * together so a screen reader announces which field is wrong and why.
 */
import { useId, type InputHTMLAttributes, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { useTranslation } from "react-i18next";
import styles from "./Field.module.css";

interface FieldOwnProps {
  label: string;
  /** Help shown under the control, read as part of its description. */
  hint?: string;
  /** Already-translated error text; marks the control invalid and describes it. */
  error?: string;
}

type InputFieldProps = FieldOwnProps & { as?: "input" } & InputHTMLAttributes<HTMLInputElement>;
type TextareaFieldProps = FieldOwnProps & { as: "textarea" } & TextareaHTMLAttributes<HTMLTextAreaElement>;
type SelectFieldProps = FieldOwnProps & { as: "select" } & SelectHTMLAttributes<HTMLSelectElement>;
export type FieldProps = InputFieldProps | TextareaFieldProps | SelectFieldProps;

/**
 * One field. `required` is set on the control (announced once by the screen reader); the
 * visible marker is hidden from it so "required" is not read twice.
 */
export function Field(props: FieldProps) {
  const { t } = useTranslation();
  const ownId = useId();
  const { label, hint, error, id = ownId, className, as = "input", ...control } = props;
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy = [error ? errorId : undefined, hint ? hintId : undefined].filter(Boolean).join(" ");
  const shared = {
    id,
    className: [styles.control, error ? styles.invalid : undefined, className].filter(Boolean).join(" "),
    "aria-invalid": error ? true : undefined,
    "aria-describedby": describedBy || undefined,
  };
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={id}>
        {label}
        {"required" in control && control.required ? (
          <span className={styles.marker} aria-hidden="true" title={t("design-system:required")}>
            {"*"}
          </span>
        ) : null}
      </label>
      {renderControl(as, control, shared)}
      {hint ? (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className={styles.error}>
          {error}
        </p>
      ) : null}
    </div>
  );
}

interface SharedProps {
  id: string;
  className: string;
  "aria-invalid": boolean | undefined;
  "aria-describedby": string | undefined;
}

/** The control `as` asks for, with the field's ids and state (`control` matches `as`). */
function renderControl(as: "input" | "textarea" | "select", control: object, shared: SharedProps) {
  if (as === "textarea") {
    return <textarea {...(control as TextareaHTMLAttributes<HTMLTextAreaElement>)} {...shared} />;
  }
  if (as === "select") {
    return <select {...(control as SelectHTMLAttributes<HTMLSelectElement>)} {...shared} />;
  }
  return <input {...(control as InputHTMLAttributes<HTMLInputElement>)} {...shared} />;
}
