/**
 * The shell notice for a signed-in viewer whose email is not confirmed yet (spec feature 1, soft
 * policy: nothing is blocked). Offers "Resend" and can be dismissed for the session; it never
 * shows the address back. Not shown on the verify page itself, which says the same thing.
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router";
import { ApiError } from "../../api/ApiError";
import { useViewer } from "../../app/shell";
import { Alert, Button } from "../../design-system";
import styles from "./VerifyEmailNotice.module.css";
import { VERIFY_EMAIL_PATH } from "./accountPaths";
import { useResendVerification } from "./useAccountEmail";

const DISMISSED_KEY = "tadrij.verifyNoticeDismissed";

/** True when this tab already dismissed the notice; storage may be blocked, then it just shows. */
function wasDismissed(): boolean {
  try {
    return window.sessionStorage.getItem(DISMISSED_KEY) === "1";
  } catch {
    return false;
  }
}

/** The notice, or nothing for visitors, verified viewers and a dismissed session. */
export function VerifyEmailNotice() {
  const { t } = useTranslation();
  const { viewer } = useViewer();
  const { pathname } = useLocation();
  const resend = useResendVerification();
  const [dismissed, setDismissed] = useState(wasDismissed);

  if (!viewer || viewer.email_verified || dismissed || pathname.endsWith(VERIFY_EMAIL_PATH)) return null;

  const dismiss = (): void => {
    try {
      window.sessionStorage.setItem(DISMISSED_KEY, "1");
    } catch {
      // Not remembered across reloads; hidden for now.
    }
    setDismissed(true);
  };

  const failure = resend.error instanceof ApiError ? resend.error : null;
  const message = resend.isSuccess
    ? t("auth:verifyNotice.sent")
    : failure?.status === 429
      ? t("auth:verifyNotice.wait")
      : failure?.status === 503
        ? t("auth:verifyNotice.unavailable")
        : resend.isError
          ? t("auth:errors.generic")
          : null;

  return (
    <div className={styles.notice} role="region" aria-label={t("auth:verifyNotice.label")}>
      <Alert
        tone={resend.isError ? "error" : "info"}
        title={t("auth:verifyNotice.text")}
        action={
          <span className={styles.actions}>
            <Button
              variant="secondary"
              size="sm"
              disabled={resend.isPending || resend.isSuccess}
              aria-busy={resend.isPending}
              onClick={() => {
                resend.mutate();
              }}
            >
              {t("auth:verifyNotice.resend")}
            </Button>
            <Button variant="secondary" size="sm" onClick={dismiss}>
              {t("auth:verifyNotice.dismiss")}
            </Button>
          </span>
        }
      >
        {message}
      </Alert>
    </div>
  );
}
