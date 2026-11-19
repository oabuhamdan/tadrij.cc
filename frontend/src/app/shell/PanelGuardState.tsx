/**
 * What a panel address shows instead of the panel (spec feature 4, guard): a skeleton while the
 * viewer is unknown, "Sign in to open your panel" for a visitor, "You do not have this panel"
 * for a viewer without it. Drawn in the public frame, so nothing of the panel appears.
 */
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router";
import { ButtonLink, EmptyState, LoadingState } from "../../design-system";
import { PANEL_LABEL_KEY } from "./panelLabels";
import styles from "./PanelLayout.module.css";
import { SiteLayout } from "./SiteLayout";
import { ACCOUNT_PATHS, HOME_PATH, panelHomePath } from "./sitePaths";
import type { ViewerState } from "./viewer";

export function PanelGuardState({ viewerState }: { viewerState: ViewerState }) {
  return (
    <SiteLayout>
      <div className={styles.guard}>
        <GuardMessage viewerState={viewerState} />
      </div>
    </SiteLayout>
  );
}

/** Sign in, then back to this panel address (`?next`, checked by the sign-in page). */
function useSignInHref(): string {
  const { pathname, search } = useLocation();
  return `${ACCOUNT_PATHS.signIn}?${new URLSearchParams({ next: pathname + search }).toString()}`;
}

function GuardMessage({ viewerState }: { viewerState: ViewerState }) {
  const { t } = useTranslation();
  const signInHref = useSignInHref();
  const viewer = viewerState.viewer;
  if (viewerState.status === "loading") return <LoadingState />;
  if (viewer === null) {
    return (
      <EmptyState
        illustration="trail"
        headingLevel={1}
        title={t("app:panel.signInTitle")}
        body={t("app:panel.signInBody")}
        primaryAction={<ButtonLink to={signInHref}>{t("app:account.signIn")}</ButtonLink>}
      />
    );
  }
  const ownPanel = viewer.panels[0];
  return (
    <EmptyState
      headingLevel={1}
      title={t("app:panel.noAccessTitle")}
      body={t("app:panel.noAccessBody")}
      primaryAction={
        ownPanel ? <ButtonLink to={panelHomePath(ownPanel)}>{t(PANEL_LABEL_KEY[ownPanel])}</ButtonLink> : undefined
      }
      secondaryAction={
        <ButtonLink to={HOME_PATH} variant="secondary">
          {t("app:panel.backHome")}
        </ButtonLink>
      }
    />
  );
}
