/** What a draft or coming-soon path still needs to go live (ADR 0018), read from the row's `go_live`; each missing item has its fix button. */
import { useTranslation } from "react-i18next";
import { Button, CheckIcon } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./GoLiveChecklist.module.css";
import { checklistKind, type SettingsFocus } from "./pathRow";
import type { AdminPath } from "./useAdminPaths";

type Needed = AdminPath["go_live"]["missing"][number];
const NEEDED: readonly Needed[] = ["owner", "audience", "hours"];

interface Props {
  path: AdminPath;
  onFixOwner: () => void;
  onFixSettings: (focus: SettingsFocus) => void;
}

/** The checklist block of a card: nothing for a live path. */
export function GoLiveChecklist({ path, onFixOwner, onFixSettings }: Props) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  const kind = checklistKind(path);
  if (kind === "hidden") return null;
  const title = path.title[lang];

  if (kind === "ready") {
    return (
      <section className={`${styles.box} ${styles.ready}`} aria-label={t("goLive.readyTitle")}>
        <p className={styles.heading}>
          <CheckIcon size={16} />
          {t("goLive.readyTitle")}
        </p>
        <div>
          <Button size="sm" variant="secondary" aria-label={t("goLive.settingsNamed", { title })} onClick={() => { onFixSettings("status"); }}>
            {t("goLive.settings")}
          </Button>
        </div>
        <Advice path={path} />
      </section>
    );
  }

  return (
    <section className={styles.box} aria-label={t("goLive.title")}>
      <p className={styles.heading}>{t("goLive.title")}</p>
      <ul className={styles.list}>
        {NEEDED.map((item) => {
          const missing = path.go_live.missing.includes(item);
          return (
            <li key={item} className={styles.row}>
              <span className={`${styles.mark} ${missing ? styles.markMissing : styles.markDone}`} aria-hidden="true">
                {missing ? "✕" : <CheckIcon size={12} />}
              </span>
              <span className={styles.text}>
                {t(`goLive.item.${item}`)}
                <span className={styles.state}>{t(missing ? "goLive.missing" : "goLive.done")}</span>
              </span>
              {missing ? (
                <Button
                  size="sm"
                  variant="secondary"
                  aria-label={t(`goLive.fix.${item}Named`, { title })}
                  onClick={() => {
                    if (item === "owner") onFixOwner();
                    else onFixSettings(item);
                  }}
                >
                  {t(`goLive.fix.${item}`)}
                </Button>
              ) : null}
            </li>
          );
        })}
      </ul>
      <Advice path={path} />
    </section>
  );
}

/** Non-blocking hints: the path can go live without them. */
function Advice({ path }: { path: AdminPath }) {
  const { t } = useTranslation("admin-paths");
  if (path.go_live.advice.length === 0) return null;
  return (
    <div className={styles.advice}>
      <p className={styles.adviceTitle}>{t("goLive.suggested")}</p>
      <ul className={styles.adviceList}>
        {path.go_live.advice.map((item) => (
          <li key={item}>{t(`goLive.advice.${item}`)}</li>
        ))}
      </ul>
    </div>
  );
}
