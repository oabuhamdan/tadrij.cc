/**
 * "Continue with Google" and the "or with email" divider (P12), shown only when the deployment
 * has Google sign-in (`GET /api/site` `google_sign_in`). It is a plain link: the browser goes to
 * the API start route, which redirects to Google; no Google script is loaded here (ADR 0016).
 * A safe `?next` rides along so the person lands where they were going.
 */
import { useTranslation } from "react-i18next";
import { useSiteInfo } from "../../app/shell";
import { GOOGLE_START_PATH } from "./accountPaths";
import styles from "./AuthPage.module.css";
import { safeNext } from "./safeNext";

interface GoogleButtonProps {
  /** The raw `?next` of the page. */
  next: string | null;
}

/** The button and divider, or nothing while the site info loads or when Google sign-in is off. */
export function GoogleButton({ next }: GoogleButtonProps) {
  const { t } = useTranslation();
  const siteInfo = useSiteInfo();
  if (!siteInfo?.google_sign_in) return null;
  const safe = safeNext(next);
  const href = safe ? `${GOOGLE_START_PATH}?${new URLSearchParams({ next: safe }).toString()}` : GOOGLE_START_PATH;
  return (
    <>
      <a className={styles.google} href={href}>
        {t("auth:google.button")}
      </a>
      <p className={styles.divider}>{t("auth:google.divider")}</p>
    </>
  );
}
