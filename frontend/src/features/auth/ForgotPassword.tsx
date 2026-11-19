/**
 * "Forgot your password?" (P12, an inert link in the design). There is no reset email in v1
 * (ADR 0005), so it is a disclosure explaining how to get back in: write to the team's contact
 * address from the account's email. While the address loads, or if it cannot be read, the note
 * points to the Contact Us page instead.
 */
import { useId, useState } from "react";
import { Trans, useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PUBLIC_PATHS, useSiteInfo } from "../../app/shell";
import styles from "./AuthPage.module.css";

/** The disclosure button and, when open, the recovery note. */
export function ForgotPassword() {
  const { t } = useTranslation();
  const noteId = useId();
  const [open, setOpen] = useState(false);
  const siteInfo = useSiteInfo();

  return (
    <div className={styles.forgot}>
      <button
        type="button"
        className={styles.forgotButton}
        aria-expanded={open}
        aria-controls={noteId}
        onClick={() => {
          setOpen((was) => !was);
        }}
      >
        {t("auth:forgot.link")}
      </button>
      <p id={noteId} className={styles.forgotNote} hidden={!open}>
        {siteInfo ? (
          <Trans
            i18nKey="auth:forgot.body"
            values={{ email: siteInfo.contact_email }}
            components={{
              mail: (
                <a href={`mailto:${siteInfo.contact_email}`} dir="ltr">
                  {siteInfo.contact_email}
                </a>
              ),
            }}
          />
        ) : (
          <Trans i18nKey="auth:forgot.bodyNoEmail" components={{ contact: <Link to={PUBLIC_PATHS.contact} /> }} />
        )}
      </p>
    </div>
  );
}
