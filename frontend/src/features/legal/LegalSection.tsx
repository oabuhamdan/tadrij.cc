/** One section of a legal document: a heading, paragraphs, an optional list and closing paragraphs. */
import { Trans, useTranslation } from "react-i18next";
import styles from "./Legal.module.css";

interface LegalSectionProps {
  /** The document, `privacy` or `terms`. */
  doc: string;
  /** The section's key inside that document. */
  section: string;
  /** The team's public address, put into the `<mail>` tag of the copy. */
  email: string;
}

/** The strings under `<doc>.<section>.<part>` as a list (empty when the section has no such part). */
function useLines(doc: string, section: string, part: string): string[] {
  const { t } = useTranslation("legal");
  const lines = t(`${doc}.${section}.${part}`, { returnObjects: true, defaultValue: [] });
  return Array.isArray(lines) ? (lines as string[]) : [];
}

export function LegalSection({ doc, section, email }: LegalSectionProps) {
  const { t } = useTranslation("legal");
  const body = useLines(doc, section, "body");
  const list = useLines(doc, section, "list");
  const after = useLines(doc, section, "after");
  const mail = (
    <a href={`mailto:${email}`} dir="ltr" className={styles.address}>
      {email}
    </a>
  );

  const paragraphs = (part: string, lines: string[]) =>
    lines.map((_, index) => (
      <p key={`${part}${index}`} className={styles.paragraph}>
        <Trans i18nKey={`legal:${doc}.${section}.${part}.${index}`} values={{ email }} components={{ mail }} />
      </p>
    ));

  return (
    <section aria-labelledby={`${doc}-${section}`} className={styles.section}>
      <h2 id={`${doc}-${section}`} className={styles.heading}>
        {t(`${doc}.${section}.title`)}
      </h2>
      {paragraphs("body", body)}
      {list.length > 0 ? (
        <ul className={styles.list}>
          {list.map((_, index) => (
            <li key={index}>{t(`${doc}.${section}.list.${index}`)}</li>
          ))}
        </ul>
      ) : null}
      {paragraphs("after", after)}
    </section>
  );
}
