/** The confirmation that replaces the form after a send; focus lands on its heading. */
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Button, ButtonLink, CheckIcon } from "../../design-system";
import { PUBLIC_PATHS } from "../../app/shell";
import styles from "./Contact.module.css";

export function ContactSent({ onAgain }: { onAgain: () => void }) {
  const { t } = useTranslation();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);

  return (
    <div role="status" className={styles.sent}>
      <span className={styles.badge} aria-hidden="true">
        <CheckIcon size={26} />
      </span>
      <h2 ref={heading} tabIndex={-1} className={styles.sentTitle}>
        {t("contact:sent.title")}
      </h2>
      <p className={styles.sentBody}>{t("contact:sent.body")}</p>
      <div className={styles.sentActions}>
        <ButtonLink to={PUBLIC_PATHS.roadmaps} size="md">
          {t("contact:sent.browse")}
        </ButtonLink>
        <Button variant="secondary" size="md" onClick={onAgain}>
          {t("contact:sent.again")}
        </Button>
      </div>
    </div>
  );
}
