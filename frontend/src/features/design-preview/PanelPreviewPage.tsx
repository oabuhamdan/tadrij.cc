/**
 * `/design-system/panel/:panel`: a sample panel screen in `PanelLayout` for `student`, `owner`
 * or `admin`, with sample badges (one zero, so a hidden badge can be checked) and the real
 * viewer, so journeys can check the side menu and the guard (dev and e2e builds only). Other
 * values show the not-found page.
 */
import { useTranslation } from "react-i18next";
import { useParams } from "react-router";
import { NotFoundPage } from "../../app/NotFoundPage";
import { HOME_PATH, PANELS, PanelLayout, usePageTitle, type Panel, type PanelBadges } from "../../app/shell";
import styles from "./DesignPreview.module.css";

/** Sample "new" counts as the design shows them (PanelSide.dc.html), plus a zero. */
const SAMPLE_BADGES: { [P in Panel]: PanelBadges<P> } = {
  student: { live: 1, courses: 0 },
  owner: { students: 3, editor: 0, contrib: 5 },
  admin: { users: 0, paths: 1, content: 2, contrib: 2 },
};

function asPanel(value: string | undefined): Panel | null {
  return PANELS.find((panel) => panel === value) ?? null;
}

export function PanelPreviewPage() {
  const panel = asPanel(useParams().panel);
  if (panel === null) return <NotFoundPage />;
  return <PanelSample panel={panel} />;
}

function PanelSample({ panel }: { panel: Panel }) {
  const { t } = useTranslation();
  const title = t(`app:panels.${panel}`);
  usePageTitle(title);
  return (
    <PanelLayout
      panel={panel}
      active="overview"
      back={{ to: HOME_PATH, label: t("app:back.home") }}
      crumb={title}
      badges={SAMPLE_BADGES[panel]}
    >
      <div className={styles.panelSample}>
        <h1 className={styles.title}>{title}</h1>
        <p className={styles.intro}>{t("design-preview:panel.intro")}</p>
      </div>
    </PanelLayout>
  );
}
