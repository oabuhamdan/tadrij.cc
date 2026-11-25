/**
 * What the viewer can do about the session, by who they are and the clock: sign up to join (visitor),
 * register, cancel, and join from 10 minutes before the start (registered). Nothing once it ended:
 * the recording replaces it.
 */
import { useTranslation } from "react-i18next";
import { ApiError } from "../../api/ApiError";
import { useNow } from "../../clock";
import { Alert, Button, ButtonLink } from "../../design-system";
import { httpsUrlOrNull } from "../../design-system/media";
import { ACCOUNT_PATHS } from "../../app/shell";
import { AddToCalendarButton } from "./AddToCalendarButton";
import { Countdown } from "./Countdown";
import { countdownAt } from "./countdown";
import styles from "./JoinPanel.module.css";
import { useRegistration } from "./useLiveSession";
import type { LiveSessionDetailData } from "./useLiveSession";

/** The sign-in address that comes back to this session (`next` is a path inside the app). */
function signInPath(slug: string): string {
  return `${ACCOUNT_PATHS.signIn}?next=${encodeURIComponent(`/live/${slug}`)}`;
}

export function JoinPanel({ session }: { session: LiveSessionDetailData }) {
  const { t } = useTranslation();
  const now = useNow().getTime();
  const ended =
    countdownAt(Date.parse(session.starts_at), Date.parse(session.ends_at), now)
      .phase === "ended";
  const { register, cancel } = useRegistration(session.slug);
  const pending = register.isPending || cancel.isPending;
  const failure = register.error ?? cancel.error;
  const viewer = session.viewer;
  const joinUrl = httpsUrlOrNull(viewer?.join_url);

  return (
    <div className={styles.panel}>
      <Countdown
        startsAt={session.starts_at}
        endsAt={session.ends_at}
        hasRecording={session.has_recording}
        variant="panel"
      />
      {ended ? null : (
        <>
          {failure ? (
            <Alert tone="error" title={t("live:session.registerError")}>
              {failure instanceof ApiError ? failure.message : null}
            </Alert>
          ) : null}
          {viewer === null ? (
            <ButtonLink to={signInPath(session.slug)} size="lg">
              {t("live:session.signUpToJoin")}
            </ButtonLink>
          ) : null}
          {viewer && !viewer.registered ? (
            <Button
              disabled={pending}
              aria-busy={pending}
              onClick={() => {
                register.mutate();
              }}
            >
              {t("live:session.register")}
            </Button>
          ) : null}
          {viewer?.registered ? (
            <>
              {viewer.can_join && joinUrl ? (
                <a
                  className={styles.join}
                  href={joinUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {t("live:session.join")}
                  <span className="visually-hidden">
                    {" "}
                    {t("live:session.newTab")}
                  </span>
                </a>
              ) : (
                <p className={styles.registered}>
                  {t("live:session.registered")}
                </p>
              )}
              <Button
                variant="secondary"
                size="md"
                disabled={pending}
                aria-busy={pending}
                onClick={() => {
                  cancel.mutate();
                }}
              >
                {t("live:session.cancel")}
              </Button>
            </>
          ) : null}
          <AddToCalendarButton slug={session.slug} />
        </>
      )}
      {ended ? null : (
        <p className={styles.note}>{t("live:session.joinNote")}</p>
      )}
    </div>
  );
}
