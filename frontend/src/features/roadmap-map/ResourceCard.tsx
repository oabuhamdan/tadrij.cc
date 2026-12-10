/** One resource of a level: kind, title and meta, a Details toggle and the action that opens it in a new tab. Text is rendered as text; links pass the https check. */
import { useId, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useLanguage } from "../../i18n/useLanguage";
import { EnglishOnlyBadge } from "../missing-arabic/EnglishOnlyBadge";
import type { ResourceData } from "./mapTypes";
import styles from "./ResourceCard.module.css";
import { safeHttpsUrl } from "./safeUrl";

type Kind = ResourceData["kind"];

const ICON_PATHS: Record<Kind, ReactNode> = {
  video: (
    <>
      <rect x="3" y="6" width="13" height="12" rx="2" />
      <path d="M16 10l5-3v10l-5-3" />
    </>
  ),
  book: (
    <>
      <path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z" />
      <path d="M4 21V5" />
    </>
  ),
  article: (
    <>
      <path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1" />
      <path d="M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1" />
    </>
  ),
  project: <path d="M8 8l-4 4 4 4M16 8l4 4-4 4" />,
};

export function KindIcon({ kind }: { kind: Kind }) {
  return (
    <span className={styles.icon} aria-hidden="true">
      <svg
        width="20"
        height="20"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        {ICON_PATHS[kind]}
      </svg>
    </span>
  );
}

/** The extra links of the details, only those that pass the https check. */
function ExtraLinks({ resource }: { resource: ResourceData }) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  const links = resource.links.flatMap((link) => {
    const url = safeHttpsUrl(link.url);
    return url ? [{ label: link.label[lang], url }] : [];
  });
  if (links.length === 0) return null;
  return (
    <div className={styles.extras}>
      {links.map((link) => (
        <a
          key={link.url}
          href={link.url}
          target="_blank"
          rel="noopener noreferrer"
          className={styles.extra}
        >
          {link.label}
          <span className="visually-hidden">
            {t("roadmap-map:links.opensNewTab")}
          </span>
        </a>
      ))}
    </div>
  );
}

/** About, numbered steps, links, "You know you are done when:" and the tip. */
function Details({
  id,
  open,
  resource,
}: {
  id: string;
  open: boolean;
  resource: ResourceData;
}) {
  const { t } = useTranslation();
  const { lang } = useLanguage();
  return (
    <div id={id} hidden={!open} className={styles.details}>
      {resource.about ? (
        <p className={styles.about}>{resource.about[lang]}</p>
      ) : null}
      {resource.steps.length > 0 ? (
        <div>
          <strong className={styles.small}>
            {t("roadmap-map:panel.steps")}
          </strong>
          <ol className={styles.steps}>
            {resource.steps.map((step) => (
              <li key={step.en}>{step[lang]}</li>
            ))}
          </ol>
        </div>
      ) : null}
      <ExtraLinks resource={resource} />
      {resource.done_when ? (
        <p className={styles.done}>
          <strong>{t("roadmap-map:panel.doneWhen")}</strong>
          <span>{resource.done_when[lang]}</span>
        </p>
      ) : null}
      {resource.tip ? (
        <p className={styles.tip}>
          {t("roadmap-map:panel.tip")} {resource.tip[lang]}
        </p>
      ) : null}
    </div>
  );
}

/** `defaultOpen` starts with the details showing (the owner's preview); `badgeLink` false draws the "English only" badge as plain text. */
export function ResourceCard({
  resource,
  defaultOpen = false,
  badgeLink = true,
}: {
  resource: ResourceData;
  defaultOpen?: boolean;
  badgeLink?: boolean;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(defaultOpen);
  const detailsId = useId();
  const { lang } = useLanguage();
  const url = safeHttpsUrl(resource.url);
  const isProject = resource.kind === "project";
  const toggle = () => {
    setOpen((value) => !value);
  };
  const actionLabel = t(`roadmap-map:panel.action.${resource.kind}`);

  return (
    <li className={`${styles.card} ${open ? styles.open : ""}`}>
      <div className={styles.row}>
        <KindIcon kind={resource.kind} />
        <span className={styles.text}>
          <span className={styles.kind}>
            {t(`roadmap-map:panel.kind.${resource.kind}`)}
          </span>
          <strong className={styles.title} dir="auto">
            {resource.title[lang]}
          </strong>
          {resource.meta ? (
            <span className={styles.meta} dir="auto">
              {resource.meta[lang]}
            </span>
          ) : null}
          {resource.language === "en" ? <EnglishOnlyBadge asLink={badgeLink} /> : null}
        </span>
        <button
          type="button"
          className={styles.toggle}
          aria-expanded={open}
          aria-controls={detailsId}
          onClick={toggle}
        >
          {t("roadmap-map:panel.details")}
          <svg
            className={styles.chevron}
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <path d="M6 9l6 6 6-6" />
          </svg>
        </button>
        {isProject ? (
          <button
            type="button"
            className={styles.action}
            onClick={() => {
              setOpen(true);
            }}
          >
            {actionLabel}
          </button>
        ) : url ? (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className={`${styles.action} ${resource.kind === "video" ? styles.primary : ""}`}
          >
            {actionLabel}
            <span className="visually-hidden">
              {t("roadmap-map:links.opensNewTab")}
            </span>
          </a>
        ) : null}
      </div>
      <Details id={detailsId} open={open} resource={resource} />
    </li>
  );
}
