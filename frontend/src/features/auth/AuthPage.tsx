/**
 * P12, the sign-in and sign-up screen: the tabs and the chosen tab's form in a card at the
 * inline start, and the aside saying what an account adds. A signed-in viewer never sees it:
 * they go to a safe `?next` or their dashboard, which is also where signing in lands; right
 * after signing up they go to onboarding (design note `n_P12`: Sign up → S01, sign in → S02).
 */
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useSearchParams } from "react-router";
import {
  HOME_PATH,
  onboardingHref,
  PUBLIC_PATHS,
  SiteLayout,
  panelHomePath,
  usePageTitle,
  useViewer,
} from "../../app/shell";
import { Alert, LoadingState } from "../../design-system";
import styles from "./AuthPage.module.css";
import { AUTH_PANEL_ID, AuthTabs, authTabId, type AuthTab } from "./AuthTabs";
import { parseCarriedRoute } from "../onboarding/carriedRoute";
import { trackEvent } from "../analytics/tag";
import { safeNext, signUpArrival } from "./safeNext";
import { SignInForm } from "./SignInForm";
import { SignUpForm } from "./SignUpForm";

const ASIDE_POINTS = ["progress", "continue", "live", "community"] as const;

interface AuthPageProps {
  tab: AuthTab;
}

/** The auth page for one tab: redirects a signed-in viewer, else shows the tabs, the form and the aside. */
export function AuthPage({ tab }: AuthPageProps) {
  const { t } = useTranslation();
  const viewerState = useViewer();
  const [searchParams] = useSearchParams();
  const next = searchParams.get("next");
  // A route tried before sign-up (`?path&depth`), validated; kept on the tabs and carried to onboarding.
  const route = parseCarriedRoute(searchParams);
  const carried = new URLSearchParams(
    Object.entries(route).filter((entry): entry is [string, string] => entry[1] !== null),
  ).toString();
  // Set by the form that just created the session, so the redirect below goes there.
  const [arrival, setArrival] = useState<string | null>(null);
  usePageTitle(t(`auth:tab.${tab}`));

  if (viewerState.viewer) {
    return <Navigate replace to={arrival ?? safeNext(next) ?? panelHomePath("student")} />;
  }

  return (
    <SiteLayout back={{ to: HOME_PATH, label: t("app:back.home") }} crumb={t("auth:crumb")}>
      <div className={styles.page}>
        <section className={styles.card}>
          {viewerState.status === "loading" ? (
            <LoadingState />
          ) : (
            <>
              <AuthTabs selected={tab} next={next} carried={carried} />
              <div id={AUTH_PANEL_ID} role="tabpanel" aria-labelledby={authTabId(tab)} className={styles.panel}>
                {searchParams.get("error") === "google" ? (
                  <Alert tone="error" title={t("auth:google.failed")} />
                ) : null}
                {tab === "signUp" ? (
                  <SignUpForm
                    next={next}
                    onSignedUp={() => {
                      trackEvent({ name: "sign_up" });
                      setArrival(signUpArrival(next) ?? onboardingHref(route));
                    }}
                  />
                ) : (
                  <SignInForm next={next} />
                )}
              </div>
            </>
          )}
        </section>
        <aside className={styles.aside}>
          <section className={styles.benefits} aria-labelledby="auth-aside-title">
            <h2 id="auth-aside-title" className={styles.benefitsTitle}>
              {t("auth:aside.title")}
            </h2>
            <ul className={styles.benefitsList}>
              {ASIDE_POINTS.map((point) => (
                <li key={point}>{t(`auth:aside.${point}`)}</li>
              ))}
            </ul>
          </section>
          <section className={styles.browse}>
            <p className={styles.browseText}>{t("auth:aside.notReady")}</p>
            <Link className={styles.browseLink} to={PUBLIC_PATHS.roadmaps}>
              {t("auth:aside.keepBrowsing")}
            </Link>
          </section>
        </aside>
      </div>
    </SiteLayout>
  );
}
