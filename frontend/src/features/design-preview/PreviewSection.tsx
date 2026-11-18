import type { ReactNode } from "react";
import styles from "./DesignPreview.module.css";

/** One labelled section of the preview page (a `region` named by its heading). */
export function PreviewSection({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section className={styles.section} aria-labelledby={id}>
      <h2 id={id} className={styles.sectionTitle}>
        {title}
      </h2>
      {children}
    </section>
  );
}
