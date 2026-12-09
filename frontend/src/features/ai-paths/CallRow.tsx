/** One audited call: the action in words, outcome, target, status change, token with scopes, time and path. */
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { PANEL_PATHS } from "../../app/shell/sitePaths";
import { Tag } from "../../design-system";
import { toDate } from "../../clock/clockSource";
import { formatDateTime } from "../../clock/format";
import { useTimeZone } from "../../clock/hooks";
import { useLanguage } from "../../i18n/useLanguage";
import styles from "./AiPathsPage.module.css";
import { parseTarget } from "./callTarget";
import { ScopeTags } from "./TokensBlock";
import type { AiCall, AiCallOutcome } from "./useAiCalls";

const OUTCOME_TONE: Record<AiCallOutcome, "accepted" | "level" | "soon"> = {
  created: "accepted",
  listed: "level",
  rejected: "soon",
  disabled: "soon",
  changed: "accepted",
  denied: "soon",
};

/** The target in words ("Topic intro, Level 2"); ids and slugs are user text, shown as text in a left-to-right run. */
function Target({ target }: { target: string }) {
  const { t } = useTranslation("ai-paths");
  const parts = parseTarget(target);
  return (
    <span className={styles.meta}>
      {parts.map((part, index) => (
        <span key={`${part.kind}-${index}`}>
          {index > 0 ? t("scopes.joiner") : null}
          {t(
            part.kind === "raw"
              ? "calls.target.label"
              : `calls.target.${part.kind}`,
          )}{" "}
          <bdi dir="ltr">{part.value}</bdi>
        </span>
      ))}
    </span>
  );
}

/** "Draft to Live" in words (never colour alone); only a call that recorded both statuses has one. */
function StatusChange({
  before,
  after,
}: {
  before: AiCall["status_before"];
  after: AiCall["status_after"];
}) {
  const { t } = useTranslation("ai-paths");
  if (!before || !after) return null;
  const word = (status: typeof before) => t(`calls.status.${status}`);
  return (
    <Tag tone={after === "live" ? "live" : "level"}>
      {before === after
        ? t("calls.status.same", { status: word(after) })
        : t("calls.status.change", { from: word(before), to: word(after) })}
    </Tag>
  );
}

/** One call; the token label and path title are user text and render as text. */
export function CallRow({ call }: { call: AiCall }) {
  const { t } = useTranslation("ai-paths");
  const { lang } = useLanguage();
  const zone = useTimeZone();
  const when = formatDateTime(toDate(Date.parse(call.created_at)), lang, zone);
  const showsTarget = call.target !== null && call.tool !== "set_path_status";
  return (
    <li className={styles.tokenRow}>
      <div className={styles.text}>
        <strong className={styles.name}>{t(`calls.tool.${call.tool}`)}</strong>
        <span className={styles.meta}>{when}</span>
        {showsTarget ? <Target target={call.target ?? ""} /> : null}
        <span className={styles.meta}>
          {call.token
            ? t("calls.row.token", { label: call.token.label })
            : t("calls.row.noToken")}
        </span>
        {call.token ? <ScopeTags scopes={call.token.scopes} /> : null}
        {call.path ? (
          <Link
            className={styles.callLink}
            to={`${PANEL_PATHS.owner.editor}?path=${encodeURIComponent(call.path.slug)}`}
          >
            {call.path.title[lang]}
          </Link>
        ) : null}
      </div>
      <span className={styles.scopeTags}>
        <StatusChange before={call.status_before} after={call.status_after} />
        <Tag tone={OUTCOME_TONE[call.outcome]}>
          {t(`calls.outcome.${call.outcome}`)}
        </Tag>
      </span>
    </li>
  );
}
