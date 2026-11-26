/** `/invite/:token`: a visitor is asked to sign in or up, the invited person presses Accept, every other outcome has its own state. */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { ApiError, errorKey } from "../../api/ApiError";
import { Alert, Button, ButtonLink, LoadingState } from "../../design-system";
import { HOME_PATH, PANEL_PATHS, PUBLIC_PATHS, SiteLayout, usePageTitle, useViewer } from "../../app/shell";
import { useSignOut } from "../../app/shell/useSignOut";
import styles from "./AcceptInvitationPage.module.css";
import { useAcceptInvitation } from "./useAcceptInvitation";
import { useNoReferrer } from "./useNoReferrer";

/** The `?next` the sign-in and sign-up pages send the person back with. */
function returnAddress(token: string): string {
  return `/invite/${encodeURIComponent(token)}`;
}

export function AcceptInvitationPage() {
  const { t } = useTranslation();
  const { token = "" } = useParams();
  const { status, viewer } = useViewer();
  usePageTitle(t("admin-users:accept.title"));
  useNoReferrer();
  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("admin-users:accept.crumb")}>
      <div className={styles.page}>
        {status === "loading" ? (
          <LoadingState label={t("admin-users:accept.loading")} />
        ) : viewer ? (
          <Invited token={token} />
        ) : (
          <VisitorPrompt token={token} />
        )}
      </div>
    </SiteLayout>
  );
}

function VisitorPrompt({ token }: { token: string }) {
  const { t } = useTranslation();
  const next = `?next=${encodeURIComponent(returnAddress(token))}`;
  return (
    <>
      <h1 className={styles.title}>{t("admin-users:accept.visitor.title")}</h1>
      <p className={styles.text}>{t("admin-users:accept.visitor.body")}</p>
      <div className={styles.actions}>
        <ButtonLink to={`/sign-in${next}`}>{t("admin-users:accept.visitor.signIn")}</ButtonLink>
        <ButtonLink variant="secondary" to={`/sign-up${next}`}>
          {t("admin-users:accept.visitor.signUp")}
        </ButtonLink>
      </div>
    </>
  );
}

/** Signed in: the Accept button, then whichever outcome the server gives. */
function Invited({ token }: { token: string }) {
  const { t } = useTranslation();
  const accept = useAcceptInvitation();
  const signOut = useSignOut();

  if (accept.isSuccess) {
    return (
      <>
        <h1 className={styles.title}>{t("admin-users:accept.success.title")}</h1>
        <p className={styles.text}>{t("admin-users:accept.success.body")}</p>
        <p className={styles.text}>{t("admin-users:accept.success.ownerNote")}</p>
        <div className={styles.actions}>
          <ButtonLink to={PANEL_PATHS.student.overview}>{t("admin-users:accept.success.panel")}</ButtonLink>
          <ButtonLink variant="secondary" to={PUBLIC_PATHS.trainers}>
            {t("admin-users:accept.success.trainers")}
          </ButtonLink>
        </div>
      </>
    );
  }

  const code = accept.error instanceof ApiError ? accept.error.code : null;
  if (code === "invitation_not_found" || code === "invitation_expired" || code === "invitation_wrong_account") {
    const state = code === "invitation_not_found" ? "notFound" : code === "invitation_expired" ? "expired" : "wrongAccount";
    return (
      <>
        <h1 className={styles.title}>{t(`admin-users:accept.${state}.title`)}</h1>
        <p className={styles.text}>{t(`admin-users:accept.${state}.body`)}</p>
        <div className={styles.actions}>
          {state === "wrongAccount" ? (
            <Button disabled={signOut.isPending} onClick={signOut.signOut}>
              {t("admin-users:accept.wrongAccount.signOut")}
            </Button>
          ) : null}
          <ButtonLink variant="secondary" to={HOME_PATH}>
            {t("admin-users:accept.home")}
          </ButtonLink>
        </div>
      </>
    );
  }

  return (
    <>
      <h1 className={styles.title}>{t("admin-users:accept.signedIn.title")}</h1>
      <p className={styles.text}>{t("admin-users:accept.signedIn.body")}</p>
      {accept.isError ? <Alert tone="error" title={t(errorKey(accept.error))} /> : null}
      <Button
        aria-busy={accept.isPending}
        aria-disabled={accept.isPending || undefined}
        onClick={() => {
          if (!accept.isPending) accept.mutate(token);
        }}
      >
        {accept.isPending ? t("admin-users:accept.accepting") : t("admin-users:accept.accept")}
      </Button>
    </>
  );
}
