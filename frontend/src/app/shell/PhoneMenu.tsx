/**
 * The phone menu (M01; design note `n_M01`), shown under 900px: a "Menu" button opening a
 * full-screen `Modal` (focus trap, Escape, focus return) with the account block, the six
 * sections and the language button. In a panel the account block becomes the panel's own items
 * and the viewer's other panels (spec feature 4). A signed-in viewer gets "Sign out" after the
 * panel links (item 3 `auth`). Choosing a link closes it.
 */
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useSiteSections } from "../../features/site-sections/useSiteSections";
import { Avatar, ButtonLink, ChevronForward, GithubIcon, MenuIcon, Modal } from "../../design-system";
import { LanguageButton } from "./LanguageButton";
import { Logo } from "./Logo";
import type { PanelPlace } from "./panelItems";
import { PANEL_LABEL_KEY } from "./panelLabels";
import { PhonePanelBlock } from "./PhonePanelBlock";
import styles from "./PhoneMenu.module.css";
import { useSignOut } from "./useSignOut";
import { ACCOUNT_PATHS, panelHomePath, GITHUB_URL, PUBLIC_PATHS, SPONSORS_PATH } from "./sitePaths";
import type { Viewer, ViewerState } from "./viewer";

interface PhoneMenuProps {
  viewerState: ViewerState;
  /** Set inside a panel: the menu leads with that panel's items. */
  place?: PanelPlace;
}

/** Marks the Sponsors link, as in the navbar. */
const HEART = "♥";

/** The "Menu" button and the menu it opens. */
export function PhoneMenu({ viewerState, place }: PhoneMenuProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const dialogId = useId();
  const { signOut } = useSignOut();
  const { menu } = useSiteSections();
  const close = () => {
    setOpen(false);
  };
  return (
    <>
      <button
        type="button"
        className={styles.open}
        aria-expanded={open}
        aria-controls={dialogId}
        onClick={() => {
          setOpen(true);
        }}
      >
        <MenuIcon />
        {t("app:menu.open")}
      </button>
      <Modal id={dialogId} open={open} onClose={close} title={t("app:menu.open")} closeLabel={t("app:menu.close")} size="full">
        <div className={styles.body}>
          <Logo onNavigate={close} />
          {place && viewerState.viewer ? (
            <PhonePanelBlock place={place} viewer={viewerState.viewer} onNavigate={close} />
          ) : (
            <AccountBlock viewerState={viewerState} onNavigate={close} />
          )}
          {viewerState.viewer ? (
            <button
              type="button"
              className={styles.signOut}
              onClick={() => {
                close();
                signOut();
              }}
            >
              {t("app:account.signOut")}
            </button>
          ) : null}
          <nav aria-label={t("app:nav.main")} className={styles.nav}>
            {menu.map((section) => (
              <Link key={section} to={PUBLIC_PATHS[section]} className={styles.navLink} onClick={close}>
                <span>{t(`app:nav.${section}`)}</span>
                <ChevronForward className={styles.chevron} />
              </Link>
            ))}
          </nav>
          <Link to={SPONSORS_PATH} className={styles.navLink} onClick={close}>
            <span>{HEART} {t("app:nav.sponsors")}</span>
            <ChevronForward className={styles.chevron} />
          </Link>
          <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer" className={styles.navLink} aria-label={t("app:footer.githubNewTab")}>
            <span>
              <GithubIcon size={18} /> {t("app:footer.github")}
            </span>
          </a>
          <LanguageButton look="menu" />
        </div>
      </Modal>
    </>
  );
}

interface AccountBlockProps {
  viewerState: ViewerState;
  onNavigate: () => void;
}

/** Sign up and Sign in for a visitor, the viewer's card for a signed-in person, nothing while unknown. */
function AccountBlock({ viewerState, onNavigate }: AccountBlockProps) {
  const { t } = useTranslation();
  if (viewerState.status === "loading") return null;
  if (viewerState.viewer === null) {
    return (
      <div className={styles.visitor}>
        <ButtonLink to={ACCOUNT_PATHS.signUp} className={styles.grow} onClick={onNavigate}>
          {t("app:account.signUp")}
        </ButtonLink>
        <ButtonLink to={ACCOUNT_PATHS.signIn} variant="secondary" className={`${styles.grow} ${styles.outlined}`} onClick={onNavigate}>
          {t("app:account.signIn")}
        </ButtonLink>
      </div>
    );
  }
  return <ViewerCard viewer={viewerState.viewer} onNavigate={onNavigate} />;
}

/** The signed-in card: initial, name, how many panels, one link per panel. */
function ViewerCard({ viewer, onNavigate }: { viewer: Viewer; onNavigate: () => void }) {
  const { t } = useTranslation();
  return (
    <section className={styles.card} aria-label={viewer.display_name}>
      <div className={styles.who}>
        <Avatar name={viewer.display_name} size={48} decorative />
        <span className={styles.whoText}>
          <strong className={styles.name}>{viewer.display_name}</strong>
          <span className={styles.count}>{t("app:menu.panelCount", { count: viewer.panels.length })}</span>
        </span>
      </div>
      {viewer.panels.map((panel) => (
        <Link key={panel} to={panelHomePath(panel)} className={styles.panelLink} onClick={onNavigate}>
          <span>{t(PANEL_LABEL_KEY[panel])}</span>
          {panel === "student" ? <span className={styles.hint}>{t("app:menu.studentHint")}</span> : null}
        </Link>
      ))}
    </section>
  );
}
