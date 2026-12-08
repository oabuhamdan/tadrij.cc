/** One path as an A03 card: status, owner and backup, last review (red when late), students and topics, the actions and the go-live checklist. */
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { formatDayMonthYear, intlLocale } from "../../clock/format";
import { toDate } from "../../clock/clockSource";
import { Button, ButtonLink, Thumb } from "../../design-system";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./PathCard.module.css";
import { GoLiveChecklist } from "./GoLiveChecklist";
import { PathOwnerDialog } from "./PathOwnerDialog";
import { PathSettingsDialog } from "./PathSettingsDialog";
import { needsReviewDate, ownerActionFor, reviewLabel, type SettingsFocus } from "./pathRow";
import type { AdminPath, PathOwner } from "./useAdminPaths";

interface Props {
  path: AdminPath;
  /** True for the card just created: it scrolls into view and takes focus. */
  focused: boolean;
}

/** Owner or backup name, with a note when that trainer cannot sign in yet. */
function Person({ person }: { person: PathOwner | null }) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  if (person === null) return <>{t("card.unset")}</>;
  return (
    <>
      {person.name[lang]}
      {person.has_account ? null : <span className={styles.note}>{t("owner.noSignIn")}</span>}
    </>
  );
}

/** The review line of a card: words first, red only as extra emphasis. */
function Review({ path }: { path: AdminPath }) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  const label = reviewLabel(path);
  if (label.kind === "none") return <>{"—"}</>;
  if (label.kind === "never") return <span className={styles.late}>{t("card.neverReviewed")}</span>;
  const date = formatDayMonthYear(toDate(Date.parse(`${label.date}T12:00:00Z`)), lang, "UTC");
  if (label.lateDays === null) return <>{date}</>;
  return <span className={styles.late}>{t("card.reviewLate", { date, count: label.lateDays })}</span>;
}

/** A path card: Owner opens the owner dialog; Settings, Set review date and the checklist fixes open the settings dialog on the field they name. */
export function PathCard({ path, focused }: Props) {
  const { t } = useTranslation("admin-paths");
  const { lang } = useLanguage();
  const [ownerOpen, setOwnerOpen] = useState(false);
  const [settings, setSettings] = useState<SettingsFocus | null>(null);
  const card = useRef<HTMLElement>(null);
  const ownerAction = ownerActionFor(path);
  const title = path.title[lang];
  const number = new Intl.NumberFormat(intlLocale(lang));

  useEffect(() => {
    if (!focused) return;
    card.current?.scrollIntoView({ block: "center" });
    card.current?.focus();
  }, [focused]);

  return (
    <article ref={card} tabIndex={-1} aria-label={title} className={`${styles.card} ${path.status === "draft" ? styles.draft : ""}`}>
      <div className={styles.cover}>
        <Thumb coverUrl={path.cover_url} height={96} decorative />
      </div>
      <div className={styles.head}>
        <strong dir="auto" className={styles.name}>
          {title}
          {lang === "ar" ? (
            <span dir="ltr" className={styles.other}>{` · ${path.title.en}`}</span>
          ) : null}
        </strong>
        <span className={`${styles.chip} ${path.status === "draft" ? styles.chipDraft : ""}`}>{t(`status.${path.status}`)}</span>
      </div>
      <dl className={styles.facts}>
        <div className={styles.fact}>
          <dt>{t("card.field")}</dt>
          <dd dir="auto">{path.field.name[lang]}</dd>
        </div>
        <div className={styles.fact}>
          <dt>{t("card.owner")}</dt>
          <dd><Person person={path.owner} /></dd>
        </div>
        <div className={styles.fact}>
          <dt>{t("card.backup")}</dt>
          <dd><Person person={path.backup_owner} /></dd>
        </div>
        <div className={styles.fact}>
          <dt>{t("card.review")}</dt>
          <dd><Review path={path} /></dd>
        </div>
        <div className={styles.fact}>
          <dt>{t("card.usage")}</dt>
          <dd>{`${number.format(path.students)} · ${number.format(path.topics)}`}</dd>
        </div>
      </dl>
      <div className={styles.actions}>
        <ButtonLink size="md" to={`/owner/editor?path=${encodeURIComponent(path.slug)}`} aria-label={t("card.openEditorNamed", { title })}>
          {t("card.openEditor")}
        </ButtonLink>
        <Button size="md" variant="secondary" aria-label={t(`action.${ownerAction}Named`, { title })} onClick={() => { setOwnerOpen(true); }}>
          {t(`action.${ownerAction}`)}
        </Button>
        <Button size="md" variant="secondary" aria-label={t("action.settingsNamed", { title })} onClick={() => { setSettings("status"); }}>
          {t("action.settings")}
        </Button>
        {needsReviewDate(path) ? (
          <Button size="md" variant="secondary" aria-label={t("action.reviewNamed", { title })} onClick={() => { setSettings("review"); }}>
            {t("action.review")}
          </Button>
        ) : null}
      </div>
      <GoLiveChecklist path={path} onFixOwner={() => { setOwnerOpen(true); }} onFixSettings={setSettings} />
      <PathOwnerDialog path={path} open={ownerOpen} onClose={() => { setOwnerOpen(false); }} />
      <PathSettingsDialog path={path} focus={settings ?? "status"} open={settings !== null} onClose={() => { setSettings(null); }} />
    </article>
  );
}
