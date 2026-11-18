/** An inline message in a page: information, success, warning or error. */
import type { ReactNode } from "react";
import styles from "./Alert.module.css";

export type AlertTone = "info" | "success" | "warning" | "error";

interface AlertProps {
  tone: AlertTone;
  title: string;
  children?: ReactNode;
  /** An optional action (a `Button` or `ButtonLink`) under the text. */
  action?: ReactNode;
}

/** An error interrupts the screen reader (`role="alert"`); the other tones wait (`status`). */
export function Alert({ tone, title, children, action }: AlertProps) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`${styles.alert} ${styles[tone] ?? ""}`}>
      <p className={styles.title}>{title}</p>
      {children ? <div className={styles.body}>{children}</div> : null}
      {action ? <div className={styles.action}>{action}</div> : null}
    </div>
  );
}
